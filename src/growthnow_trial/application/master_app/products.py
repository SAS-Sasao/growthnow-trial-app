"""商品と標準単価の保守(FN-034・FN-035。API-052〜056)。"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from ...domain.master.product import Product
from ...domain.master.standard_price import PeriodOverlap, day_before, periods_to_close
from ...domain.master.validity_period import ValidityPeriod
from ..audit_app import CREATE, UPDATE, record_change
from ..common import (
    Actor,
    BusinessError,
    Clock,
    business_date,
    changed_names,
    changes_detail,
    check_result_limit,
    invalid,
)
from .price_ports import PriceUnitOfWorkFactory, ProductCriteria

FUNCTION = "FN-034"
OVER_LIMIT = "条件に合う商品が 1,000 件を超えました。条件を絞ってください"
# 変えた項目の名前(商品は前後の値を残さない。DC-195)
LABELS = {
    "product_name": "商品名",
    "product_name_kana": "商品名カナ",
    "specification": "規格",
    "maker_name": "メーカー名",
    "class_code": "医療機器分類",
    "gtin": "GS1 バーコード番号",
    "sales_unit": "販売単位",
    "base_unit": "最小単位",
    "units_per_sales_unit": "入数",
    "lot_managed": "ロット番号管理要否",
    "serial_managed": "シリアル番号管理要否",
    "expiry_managed": "使用期限管理要否",
    "tax_code": "税区分",
    "sales_status": "販売状態",
    "discontinued_on": "販売終了日",
}


class MaintainProduct:
    def __init__(self, uow_factory: PriceUnitOfWorkFactory, clock: Clock):
        self.uow_factory = uow_factory
        self.clock = clock

    def _today(self) -> dt.date:
        return business_date(self.clock())

    def search(self, criteria: ProductCriteria, *, page: int, size: int) -> tuple[list[dict], int]:
        with self.uow_factory() as uow:
            # 複数選択は、選べる値の数まで
            if len(criteria.class_codes) > uow.products.class_count():
                raise invalid("class_code", "選べる値の数を超えています")
            total = uow.products.count(criteria)
            check_result_limit(total, OVER_LIMIT)
            rows = uow.products.search(criteria, today=self._today(), limit=size, offset=(page - 1) * size)
        return rows, total

    def view(self, product_code: str) -> dict:
        with self.uow_factory() as uow:
            product = uow.products.get(product_code)
            if product is None:
                raise BusinessError("NOT_FOUND")
            versions = uow.products.standard_prices(product_code)
        prices = [{**row, "valid_to": ValidityPeriod(row["valid_from"], row["valid_to"]).shown_end} for row in versions]
        return {**product, "standard_prices": prices}

    def register(self, product_code: str, values: dict, *, actor_id: str, client_address: str | None) -> dict:
        actor = Actor(actor_id, FUNCTION)
        with self.uow_factory() as uow:
            product = self._check(uow, product_code, values)
            uow.products.insert({"product_code": product_code, **values}, actor)
            if product.needs_lotless_row:
                uow.products.ensure_lotless_row(product_code, actor)
            self._record(uow, actor_id, client_address, CREATE, "product", product_code, None)
        return {"product_code": product_code, "version": 1}

    def update(
        self, product_code: str, values: dict, *, version: int, actor_id: str, client_address: str | None
    ) -> dict:
        actor = Actor(actor_id, FUNCTION)
        with self.uow_factory() as uow:
            before = uow.products.get(product_code)
            if before is None:
                raise BusinessError("NOT_FOUND")
            product = self._check(uow, product_code, values)
            new_version = uow.products.update(product_code, values, actor, expected_version=version)
            # 商品の行を直した後なので、同じ商品の同時の変更はここで順になる
            if product.needs_lotless_row:
                uow.products.ensure_lotless_row(product_code, actor)
            changed = changed_names(LABELS, before, values)
            self._record(uow, actor_id, client_address, UPDATE, "product", product_code, changed or None)
        return {"product_code": product_code, "version": new_version}

    def _check(self, uow, product_code: str, values: dict) -> Product:
        if Product.lacks_discontinued_date(values["sales_status"], values["discontinued_on"]):
            raise invalid("discontinued_on", "販売終了のときは入れてください")
        rank = uow.products.class_rank(values["class_code"])
        if rank is None or not uow.products.has_tax(values["tax_code"], self._today()):
            raise BusinessError("MASTER_NOT_FOUND")
        product = Product(
            product_code=product_code,
            units_per_sales_unit=values["units_per_sales_unit"],
            gtin=values["gtin"],
            lot_managed=values["lot_managed"],
        )
        if product.lacks_required_gtin(rank):
            raise BusinessError("GTIN_REQUIRED")
        return product

    def add_standard_price(
        self,
        product_code: str,
        *,
        valid_from: dt.date,
        valid_to: dt.date | None,
        price: Decimal,
        actor_id: str,
        client_address: str | None,
    ) -> dict:
        if valid_to is not None and valid_to < valid_from:
            raise invalid("valid_to", "適用開始日以後の日を入れてください")
        period = ValidityPeriod(valid_from, valid_to)
        actor = Actor(actor_id, FUNCTION)
        with self.uow_factory() as uow:
            if uow.products.lock(product_code) is None:  # 同時の追加を順にする(DP-04)
                raise BusinessError("NOT_FOUND")
            closed = self._close_versions(uow, product_code, period.start, actor)
            uow.products.insert_standard_price(
                {
                    "product_code": product_code,
                    "valid_from": period.start,
                    "valid_to": period.end,
                    "standard_price": price,
                },
                actor,
            )
            self._record(
                uow,
                actor_id,
                client_address,
                CREATE,
                "standard_price",
                f"{product_code}/{period.start.isoformat()}",
                closed,
            )
        return {"valid_from": period.start, "version": 1}

    @staticmethod
    def _close_versions(uow, product_code: str, new_start: dt.date, actor: Actor) -> str | None:
        """新しい開始日にかかる版を閉じ、操作内容(前後の値)を返す。"""
        periods = [ValidityPeriod(r["valid_from"], r["valid_to"]) for r in uow.products.standard_prices(product_code)]
        try:
            closing = periods_to_close(periods, new_start)
        except PeriodOverlap:
            raise BusinessError("PRICE_PERIOD_OVERLAP") from None
        details = []
        for old in closing:
            end = day_before(new_start)
            uow.products.close_standard_price(product_code, old.start, end, actor)
            change = changes_detail({"valid_to": "適用終了日"}, {"valid_to": old.end}, {"valid_to": end})
            details.append(f"適用開始日 {old.start.isoformat()} の{change}")
        return "、".join(details) or None

    def _record(self, uow, actor_id, client_address, operation_type, table, key, detail) -> None:
        record_change(
            uow,
            self.clock,
            actor_id=actor_id,
            client_address=client_address,
            operation_type=operation_type,
            function_id=FUNCTION,
            table=table,
            key=key,
            detail=detail,
        )
