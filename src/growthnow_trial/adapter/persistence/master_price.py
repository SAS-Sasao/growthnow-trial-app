"""商品・標準単価・契約単価のリポジトリ(MD-24)。"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from sqlalchemy import text

from ...application.common import Actor
from ...application.master_app.price_ports import (
    CONTRACT_SORT_KEYS,
    PRODUCT_SORT_KEYS,
    ContractCriteria,
    ContractKey,
    ProductCriteria,
)
from ...domain.master.contract_price import APPROVED
from .locking import RowLocker
from .query import contains_any, count_rows, like_contains, order_by, page_rows, scope_condition
from .rows import insert_row, update_row

PRODUCT_COLUMNS = (
    "product_code, product_name, product_name_kana, specification, maker_name, class_code, gtin, "
    "sales_unit, base_unit, units_per_sales_unit, lot_managed, serial_managed, expiry_managed, "
    "tax_code, sales_status, discontinued_on, version"
)
# 検索で並べ替えられる項目(キー → 列)
_PRODUCT_SORT = {name: f"p.{name}" for name in PRODUCT_SORT_KEYS} | {"standard_price": "s.standard_price"}
_CONTRACT_SORT = {name: f"c.{name}" for name in CONTRACT_SORT_KEYS} | {
    "institution_name": "i.institution_name",
    "product_name": "p.product_name",
    "standard_price": "s.standard_price",
}


class _Repository:
    def __init__(self, session):
        self.session = session

    def _rows(self, sql: str, params: dict) -> list[dict]:
        return [dict(row) for row in self.session.execute(text(sql), params).mappings()]

    def _scalar(self, sql: str, params: dict):
        return self.session.execute(text(sql), params).scalar()


class SqlProductRepository(_Repository):
    def get(self, product_code: str) -> dict | None:
        rows = self._rows(f"SELECT {PRODUCT_COLUMNS} FROM product WHERE product_code = :code", {"code": product_code})
        return rows[0] if rows else None

    def lock(self, product_code: str) -> dict | None:
        return RowLocker.lock(self.session, "product", {"product_code": product_code})

    def class_rank(self, class_code: str) -> int | None:
        return self._scalar("SELECT class_rank FROM device_category WHERE class_code = :code", {"code": class_code})

    def has_tax(self, tax_code: str, on: dt.date) -> bool:
        return (
            self._scalar(
                "SELECT 1 FROM tax_type WHERE tax_code = :code AND :on BETWEEN valid_from AND valid_to LIMIT 1",
                {"code": tax_code, "on": on},
            )
            is not None
        )

    def insert(self, values: dict, actor: Actor) -> None:
        insert_row(self.session, "product", values, actor, ("product_code",))

    def update(self, product_code: str, values: dict, actor: Actor, *, expected_version: int) -> int:
        return update_row(
            self.session, "product", {"product_code": product_code}, values, actor, expected_version=expected_version
        )

    def ensure_lotless_row(self, product_code: str, actor: Actor) -> None:
        found = self._scalar(
            "SELECT 1 FROM lot WHERE product_code = :code AND lot_type = 'ロットなし' LIMIT 1", {"code": product_code}
        )
        if found is None:
            lot_id = self._scalar("SELECT nextval('lot_lot_id_seq')", {})
            insert_row(
                self.session,
                "lot",
                {"lot_id": lot_id, "product_code": product_code, "lot_type": "ロットなし", "shipping_stopped": False},
                actor,
                ("lot_id",),
            )

    def class_count(self) -> int:
        return self._scalar("SELECT count(*) FROM device_category", {})

    def count(self, criteria: ProductCriteria) -> int:
        where, params = _product_conditions(criteria)
        return count_rows(self.session, "product p", where, params)

    def search(self, criteria: ProductCriteria, *, today: dt.date, limit: int, offset: int) -> list[dict]:
        where, params = _product_conditions(criteria)
        return page_rows(
            self.session,
            "SELECT p.product_code, p.product_name, p.specification, p.maker_name, p.class_code, p.gtin, "
            "p.sales_unit, p.units_per_sales_unit, p.sales_status, s.standard_price FROM product p "
            "LEFT JOIN standard_price s ON s.product_code = p.product_code "
            "AND :today BETWEEN s.valid_from AND s.valid_to",
            where=where,
            order=order_by((*criteria.sort, ("product_code", False)), _PRODUCT_SORT),
            params={**params, "today": today},
            limit=limit,
            offset=offset,
        )

    def standard_prices(self, product_code: str) -> list[dict]:
        return self._rows(
            "SELECT valid_from, valid_to, standard_price, version FROM standard_price "
            "WHERE product_code = :code ORDER BY valid_from",
            {"code": product_code},
        )

    def standard_price_on(self, product_code: str, on: dt.date) -> Decimal | None:
        return self._scalar(
            "SELECT standard_price FROM standard_price WHERE product_code = :code "
            "AND :on BETWEEN valid_from AND valid_to",
            {"code": product_code, "on": on},
        )

    def insert_standard_price(self, values: dict, actor: Actor) -> None:
        insert_row(self.session, "standard_price", values, actor, ("product_code", "valid_from"))

    def close_standard_price(self, product_code: str, valid_from: dt.date, valid_to: dt.date, actor: Actor) -> None:
        update_row(
            self.session,
            "standard_price",
            {"product_code": product_code, "valid_from": valid_from},
            {"valid_to": valid_to},
            actor,
        )


def _product_conditions(criteria: ProductCriteria) -> tuple[str, dict]:
    parts, params = ["TRUE"], {}
    for name in ("product_code", "gtin", "sales_status"):
        value = getattr(criteria, name)
        if value:
            parts.append(f"p.{name} = :{name}")
            params[name] = value
    if criteria.keyword:
        parts.append(contains_any(("p.product_name", "p.product_name_kana", "p.specification"), "keyword"))
        params["keyword"] = like_contains(criteria.keyword)
    if criteria.maker_name:
        parts.append(contains_any(("p.maker_name",), "maker_name"))
        params["maker_name"] = like_contains(criteria.maker_name)
    if criteria.class_codes:
        parts.append("p.class_code = ANY(:class_codes)")
        params["class_codes"] = list(criteria.class_codes)
    return " AND ".join(parts), params


def _key(key: ContractKey) -> dict:
    return {"institution_code": key.institution_code, "product_code": key.product_code, "valid_from": key.valid_from}


class SqlContractPriceRepository(_Repository):
    def institution_exists(self, institution_code: str) -> bool:
        return (
            self._scalar("SELECT 1 FROM medical_institution WHERE institution_code = :code", {"code": institution_code})
            is not None
        )

    def lock(self, key: ContractKey) -> dict | None:
        return RowLocker.lock(self.session, "contract_price", _key(key))

    def lock_pair(self, institution_code: str, product_code: str) -> list[dict]:
        return RowLocker.lock_all(
            self.session,
            "contract_price",
            {"institution_code": institution_code, "product_code": product_code},
            order_by=("valid_from",),
        )

    def insert(self, values: dict, actor: Actor) -> None:
        insert_row(self.session, "contract_price", values, actor, ("institution_code", "product_code", "valid_from"))

    def update(self, key: ContractKey, values: dict, actor: Actor) -> int:
        return update_row(self.session, "contract_price", _key(key), values, actor)

    def approved_price_on(self, institution_code: str, product_code: str, on: dt.date) -> Decimal | None:
        return self._scalar(
            "SELECT contract_price FROM contract_price WHERE institution_code = :institution "
            "AND product_code = :product AND approval_status = :status AND :on BETWEEN valid_from AND valid_to",
            {"institution": institution_code, "product": product_code, "status": APPROVED, "on": on},
        )

    def count(self, criteria: ContractCriteria, *, scope: frozenset[str] | None) -> int:
        where, params = _contract_conditions(criteria, scope)
        return count_rows(self.session, "contract_price c", where, params)

    def search(
        self, criteria: ContractCriteria, *, scope: frozenset[str] | None, price_on: dt.date, limit: int, offset: int
    ) -> list[dict]:
        where, params = _contract_conditions(criteria, scope)
        keys = (("institution_code", False), ("product_code", False), ("valid_from", True))
        return page_rows(
            self.session,
            "SELECT c.institution_code, i.institution_name, c.product_code, p.product_name, c.valid_from, "
            "c.valid_to, c.contract_price, s.standard_price, c.approval_status, c.entered_by, c.approved_by, "
            "c.reject_reason, c.version FROM contract_price c "
            "JOIN medical_institution i ON i.institution_code = c.institution_code "
            "JOIN product p ON p.product_code = c.product_code "
            "LEFT JOIN standard_price s ON s.product_code = c.product_code "
            "AND :price_on BETWEEN s.valid_from AND s.valid_to",
            where=where,
            order=order_by((*criteria.sort, *keys), _CONTRACT_SORT),
            params={**params, "price_on": price_on},
            limit=limit,
            offset=offset,
        )


def _contract_conditions(criteria: ContractCriteria, scope: frozenset[str] | None) -> tuple[str, dict]:
    scope_sql, params = scope_condition("c.institution_code", scope)
    parts = [scope_sql]
    conditions = (
        ("institution_code", "c.institution_code = :institution_code"),
        ("product_code", "c.product_code = :product_code"),
        ("valid_on", ":valid_on BETWEEN c.valid_from AND c.valid_to"),
        ("valid_from_from", "c.valid_from >= :valid_from_from"),
        ("valid_from_to", "c.valid_from <= :valid_from_to"),
        ("entered_by", "c.entered_by = :entered_by"),
    )
    for name, condition in conditions:
        value = getattr(criteria, name)
        if value:
            parts.append(condition)
            params[name] = value
    if criteria.statuses:
        parts.append("c.approval_status = ANY(:statuses)")
        params["statuses"] = list(criteria.statuses)
    return " AND ".join(parts), params
