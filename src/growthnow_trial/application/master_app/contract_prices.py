"""契約単価の保守と承認(FN-036・FN-037。API-057〜061)。"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from ...domain.master.contract_price import APPROVED, ENTERED, REJECTED, ContractPrice
from ...domain.master.standard_price import PeriodOverlap, day_before, periods_to_close
from ...domain.master.validity_period import ValidityPeriod
from ..audit_app import CREATE, UPDATE, record_change
from ..common import (
    Actor,
    BusinessError,
    Clock,
    ConcurrencyConflict,
    business_date,
    changes_detail,
    check_result_limit,
    invalid,
)
from .price_ports import ContractCriteria, ContractKey, PriceUnitOfWorkFactory

FUNCTION = "FN-036"
OVER_LIMIT = "条件に合う契約単価が 1,000 件を超えました。条件を絞ってください"
# 操作内容に前後の値を入れる項目(DC-195)。差し戻し理由は自由な文なので値を残さない
LABELS = {"contract_price": "契約単価", "valid_to": "適用終了日", "approval_status": "承認状態"}


class MaintainContractPrice:
    def __init__(self, uow_factory: PriceUnitOfWorkFactory, clock: Clock):
        self.uow_factory = uow_factory
        self.clock = clock

    def search(
        self, criteria: ContractCriteria, *, scope: frozenset[str] | None, page: int, size: int
    ) -> tuple[list[dict], int]:
        price_on = criteria.valid_on or business_date(self.clock())
        with self.uow_factory() as uow:
            total = uow.contracts.count(criteria, scope=scope)
            check_result_limit(total, OVER_LIMIT)
            rows = uow.contracts.search(criteria, scope=scope, price_on=price_on, limit=size, offset=(page - 1) * size)
        return [_shown(row) for row in rows], total

    def register(
        self, key: ContractKey, *, price: Decimal, valid_to: dt.date | None, actor_id: str, client_address: str | None
    ) -> dict:
        period = _period(key.valid_from, valid_to)
        actor = Actor(actor_id, FUNCTION)
        with self.uow_factory() as uow:
            if not uow.contracts.institution_exists(key.institution_code) or uow.products.get(key.product_code) is None:
                raise BusinessError("MASTER_NOT_FOUND")
            uow.contracts.insert(
                {
                    "institution_code": key.institution_code,
                    "product_code": key.product_code,
                    "valid_from": period.start,
                    "valid_to": period.end,
                    "contract_price": price,
                    "approval_status": ENTERED,
                    "entered_by": actor_id,
                },
                actor,
            )
            self._record(uow, key, actor_id, client_address, CREATE, None)
        return {"approval_status": ENTERED, "version": 1}

    def update(
        self,
        key: ContractKey,
        *,
        version: int,
        price: Decimal,
        valid_to: dt.date | None,
        actor_id: str,
        client_address: str | None,
    ) -> dict:
        period = _period(key.valid_from, valid_to)
        changes = {"contract_price": price, "valid_to": period.end, "approval_status": ENTERED, "reject_reason": None}
        with self.uow_factory() as uow:
            row = _require(uow.contracts.lock(key), version)
            if not _contract(row).editable:
                raise BusinessError("PRICE_NOT_EDITABLE")
            new_version = uow.contracts.update(key, changes, Actor(actor_id, FUNCTION))
            self._record(uow, key, actor_id, client_address, UPDATE, changes_detail(LABELS, row, changes) or None)
        return {"approval_status": ENTERED, "version": new_version}

    def approve(
        self, key: ContractKey, *, version: int, scope: frozenset[str] | None, actor_id: str, client_address: str | None
    ) -> dict:
        _require_own_office(scope, key)
        actor = Actor(actor_id, FUNCTION)
        approved_at = self.clock()
        with self.uow_factory() as uow:
            if uow.products.lock(key.product_code) is None:  # 同じ商品の単価の直しを順にする(DP-04)
                raise BusinessError("NOT_FOUND")
            rows = uow.contracts.lock_pair(key.institution_code, key.product_code)
            row = _require(next((r for r in rows if r["valid_from"] == key.valid_from), None), version)
            _require_pending(row)
            details = [changes_detail(LABELS, row, {"approval_status": APPROVED})]
            details += self._close_approved(uow, key, rows, actor)
            new_version = uow.contracts.update(
                key, {"approval_status": APPROVED, "approved_by": actor_id, "approved_at": approved_at}, actor
            )
            self._record(uow, key, actor_id, client_address, UPDATE, "、".join(details))
        return {"approval_status": APPROVED, "approved_at": approved_at, "version": new_version}

    def reject(
        self,
        key: ContractKey,
        *,
        version: int,
        reason: str,
        scope: frozenset[str] | None,
        actor_id: str,
        client_address: str | None,
    ) -> dict:
        _require_own_office(scope, key)
        with self.uow_factory() as uow:
            row = _require(uow.contracts.lock(key), version)
            _require_pending(row)
            new_version = uow.contracts.update(
                key, {"approval_status": REJECTED, "reject_reason": reason}, Actor(actor_id, FUNCTION)
            )
            self._record(
                uow, key, actor_id, client_address, UPDATE, changes_detail(LABELS, row, {"approval_status": REJECTED})
            )
        return {"approval_status": REJECTED, "version": new_version}

    @staticmethod
    def _close_approved(uow, key: ContractKey, rows: list[dict], actor: Actor) -> list[str]:
        """新しい開始日にかかる承認した版を閉じ、操作内容(前後の値)を返す。"""
        periods = [
            _contract(r).period for r in rows if r["approval_status"] == APPROVED and r["valid_from"] != key.valid_from
        ]
        try:
            closing = periods_to_close(periods, key.valid_from)
        except PeriodOverlap:
            raise BusinessError("PRICE_PERIOD_OVERLAP") from None
        details = []
        for old in closing:
            end = day_before(key.valid_from)
            old_key = ContractKey(key.institution_code, key.product_code, old.start)
            uow.contracts.update(old_key, {"valid_to": end}, actor)
            change = changes_detail(LABELS, {"valid_to": old.end}, {"valid_to": end})
            details.append(f"適用開始日 {old.start.isoformat()} の{change}")
        return details

    def _record(self, uow, key: ContractKey, actor_id, client_address, operation_type, detail) -> None:
        record_change(
            uow,
            self.clock,
            actor_id=actor_id,
            client_address=client_address,
            operation_type=operation_type,
            function_id=FUNCTION,
            table="contract_price",
            key=f"{key.institution_code}/{key.product_code}/{key.valid_from.isoformat()}",
            detail=detail,
            institution_code=key.institution_code,
        )


def _period(valid_from: dt.date, valid_to: dt.date | None) -> ValidityPeriod:
    if valid_to is not None and valid_to < valid_from:
        raise invalid("valid_to", "適用開始日以後の日を入れてください")
    return ValidityPeriod(valid_from, valid_to)


def _contract(row: dict) -> ContractPrice:
    return ContractPrice(
        row["institution_code"],
        row["product_code"],
        ValidityPeriod(row["valid_from"], row["valid_to"]),
        row["contract_price"],
        row["approval_status"],
    )


def _require(row: dict | None, version: int) -> dict:
    """行があり、読んだ版のままであること。版は状態より先に確かめる(DC-181)。"""
    if row is None:
        raise BusinessError("NOT_FOUND")
    if row["version"] != version:
        raise ConcurrencyConflict()
    return row


def _require_pending(row: dict) -> None:
    if not _contract(row).pending:
        raise BusinessError("NOT_PENDING_APPROVAL")


def _require_own_office(scope: frozenset[str] | None, key: ContractKey) -> None:
    """承認と差し戻しは担当営業所の所長だけ(DC-186)。scope は自分の営業所の医療機関。"""
    if scope is not None and key.institution_code not in scope:
        raise BusinessError("FORBIDDEN")


def _shown(row: dict) -> dict:
    """値の無い項目と終わりの無い適用終了日は出さない。標準単価は無ければ null で出す。"""
    shown = {name: value for name, value in row.items() if value is not None}
    if ValidityPeriod(row["valid_from"], row["valid_to"]).shown_end is None:
        del shown["valid_to"]
    return {**shown, "standard_price": row["standard_price"]}
