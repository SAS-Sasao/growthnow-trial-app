"""請求先の検索・照会・登録・変更(MD-19 MaintainBillingParty。API-048〜051)。"""

from __future__ import annotations

from dataclasses import dataclass

from ...domain.master.billing_party import GROUP, BillingParty
from ..audit_app import CREATE, UPDATE, VIEW
from ..common import Actor, BusinessError, ConcurrencyConflict, changed_names, check_result_limit, invalid
from .party_common import PartyCase

FUNCTION = "FN-047"
TABLE = "billing_party"
LIMIT_MESSAGE = "条件に合う請求先が 1,000 件を超えました。条件を絞ってください"
SORT_KEYS = ("billing_code", "billing_name", "billing_type")
_LABELS = {
    "billing_name": "請求先名",
    "billing_type": "請求区分",
    "closing_day_type": "締め日区分",
    "attention": "宛名部署",
    "postal_code": "郵便番号",
    "address": "住所",
    "phone_no": "電話番号",
    "invoice_email": "請求書通知メールアドレス",
    "payer_name_kana": "振込名義カナ",
}


@dataclass(frozen=True)
class BillingCriteria:
    sort: tuple[tuple[str, bool], ...]
    billing_code: str | None = None
    keyword: str | None = None
    billing_type: str | None = None


def _check_closing(billing_type: str, closing: str | None) -> None:
    if not BillingParty.closing_fits(billing_type, closing):
        raise invalid("closing_day_type", "法人一括では必須、医療機関ごとでは入れません")


class MaintainBillingParty(PartyCase):
    def search(
        self, criteria: BillingCriteria, *, page: int, size: int, actor_id: str, client_address: str | None
    ) -> tuple[list[dict], int]:
        with self.uow_factory() as uow:
            total = uow.billing_parties.count(criteria)
            check_result_limit(total, LIMIT_MESSAGE)
            rows = uow.billing_parties.search(criteria, limit=size, offset=(page - 1) * size)
            self._record(uow, (actor_id, client_address), VIEW, FUNCTION, TABLE, None, f"請求先の検索 {total} 件")
        return rows, total

    def view(self, code: str, *, actor_id: str, client_address: str | None) -> dict:
        with self.uow_factory() as uow:
            row = uow.billing_parties.get(code)
            if row is None:
                raise BusinessError("NOT_FOUND")
            view = {"billing": row, "institutions": uow.billing_parties.members(code)}
            self._record(uow, (actor_id, client_address), VIEW, FUNCTION, TABLE, code)
        return view

    def register(self, values: dict, *, actor_id: str, client_address: str | None) -> dict:
        _check_closing(values["billing_type"], values.get("closing_day_type"))
        code = values["billing_code"]
        with self.uow_factory() as uow:
            if uow.billing_parties.get(code) is not None:
                raise BusinessError("DUPLICATE_KEY")
            uow.billing_parties.insert(values, Actor(actor_id, FUNCTION))
            self._record(uow, (actor_id, client_address), CREATE, FUNCTION, TABLE, code)
        return {"billing_code": code, "version": 1}

    def change(self, code: str, version: int, values: dict, *, actor_id: str, client_address: str | None) -> dict:
        actor = Actor(actor_id, FUNCTION)
        group = values["billing_type"] == GROUP
        if not group:
            _check_closing(values["billing_type"], values.get("closing_day_type"))
        with self.uow_factory() as uow:
            before = uow.billing_parties.lock(code)
            if before is None:
                raise BusinessError("NOT_FOUND")
            if before["version"] != version:
                raise ConcurrencyConflict()
            # 締め日区分を入れなければ変えない
            closing = (values.get("closing_day_type") or before["closing_day_type"]) if group else None
            _check_closing(values["billing_type"], closing)
            if not BillingParty.can_hold(values["billing_type"], len(uow.billing_parties.members(code))):
                raise BusinessError("BILLING_TYPE_MISMATCH")
            after = {**values, "closing_day_type": closing}
            new_version = uow.billing_parties.update(code, after, version, actor)
            changed = []
            if group and closing != before["closing_day_type"]:
                changed = self._align_members(uow, code, closing, actor)
            self._record(
                uow, (actor_id, client_address), UPDATE, FUNCTION, TABLE, code, changed_names(_LABELS, before, after)
            )
        return {"billing_code": code, "version": new_version, "changed_institutions": changed}

    @staticmethod
    def _align_members(uow, code: str, closing: str, actor: Actor) -> list[dict]:
        """属する医療機関の行を主キーの順に取り、締め日区分をそろえる(DC-118)。"""
        changed = []
        for member in uow.billing_parties.lock_members(code):
            if member["closing_day_type"] == closing:
                continue
            member_version = uow.billing_parties.set_member_closing(member["institution_code"], closing, actor)
            changed.append(
                {
                    "institution_code": member["institution_code"],
                    "institution_name": member["institution_name"],
                    "closing_day_type": closing,
                    "version": member_version,
                }
            )
        return changed
