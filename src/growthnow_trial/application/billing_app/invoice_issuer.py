"""請求書発行元設定の取得・登録(FN-052)。行は 1 つ(設定番号 1)。"""
from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from ...domain.audit import CREATE, UPDATE
from ..audit_app import RecordOperation
from ..common import Actor, Clock, ConcurrencyConflict, DuplicateKey

FUNCTION = "FN-052"
ITEMS = {
    "issuer_name": "発行元名", "postal_code": "郵便番号", "address": "住所", "phone_no": "電話番号",
    "registration_no": "適格請求書登録番号", "bank_name": "振込先銀行名", "bank_branch_name": "振込先支店名",
    "deposit_type": "預金種別", "account_no": "口座番号", "account_holder": "口座名義",
    "payment_due_months": "支払期限月数",
}


class IssuerRepository(Protocol):
    def get(self) -> dict | None: ...

    def insert(self, values: dict, actor: Actor) -> int: ...

    def update(self, values: dict, actor: Actor, version: int) -> int: ...


class MaintainInvoiceIssuer:
    def __init__(self, uow_factory: Callable, clock: Clock):
        self.uow_factory = uow_factory
        self.clock = clock

    def get(self) -> dict:
        with self.uow_factory() as uow:
            row = uow.issuer.get()
        shown = {name: row[name] if row else None for name in (*ITEMS, "version")}
        return {"registered": row is not None, **shown}

    def save(self, values: dict, version: int | None, *, actor_id: str, client_address: str | None) -> int:
        actor = Actor(actor_id, FUNCTION)
        try:
            with self.uow_factory() as uow:
                before = uow.issuer.get()
                if version is None:
                    if before is not None:
                        raise ConcurrencyConflict()
                    saved = uow.issuer.insert(values, actor)
                else:
                    saved = uow.issuer.update(values, actor, version)
                # 操作内容は項目の名前だけ(口座番号などの値は残さない)
                changed = [label for name, label in ITEMS.items()
                           if before is None or before[name] != values[name]]
                RecordOperation(uow.operation_logs, self.clock).record(
                    user_id=actor_id, operation_type=CREATE if before is None else UPDATE, function_id=FUNCTION,
                    target_table="invoice_issuer", target_key="1", operation_detail="、".join(changed) or None,
                    client_address=client_address)
        except DuplicateKey as error:  # 行が無いと読んだ後に、ほかの人が先に登録した
            raise ConcurrencyConflict() from error
        return saved
