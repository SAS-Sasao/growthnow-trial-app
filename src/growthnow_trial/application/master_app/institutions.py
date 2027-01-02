"""医療機関の検索・照会・登録・変更(MD-19 MaintainMedicalInstitution。API-038〜041)。"""

from __future__ import annotations

import datetime as dt
from collections.abc import Collection
from dataclasses import dataclass

from ...domain.access_codes import ACCOUNTING, EMPLOYED
from ...domain.master.billing_party import GROUP, BillingParty
from ...domain.master.medical_institution import DEFAULT_CLOSING, MedicalInstitution
from ..audit_app import CREATE, UPDATE, VIEW
from ..common import (
    Actor,
    BusinessError,
    ConcurrencyConflict,
    changed_names,
    check_result_limit,
    invalid,
    require_in_scope,
)
from .institution_parts import InstitutionParts

FUNCTION = "FN-032"
TABLE = "medical_institution"
LIMIT_MESSAGE = "条件に合う医療機関が 1,000 件を超えました。条件を絞ってください"
SORT_KEYS = (
    "institution_code",
    "institution_name",
    "institution_type",
    "office_code",
    "sales_rep_no",
    "closing_day_type",
    "trade_status",
    "nearest_license_valid_to",
)
_LABELS = {
    "institution_name": "医療機関名",
    "institution_name_kana": "医療機関名カナ",
    "institution_type": "医療機関種別",
    "billing_code": "請求先",
    "office_code": "担当営業所",
    "sales_rep_no": "担当営業",
    "closing_day_type": "締め日区分",
    "invoice_mail_required": "請求書郵送要否",
    "lot_on_invoice": "ロット番号記載要否",
    "consignment_enabled": "預託在庫有無",
    "web_order_enabled": "Web 注文可否",
    "edi_enabled": "EDI 接続有無",
    "edi_partner_code": "EDI 取引先コード",
    "postal_code": "郵便番号",
    "address": "住所",
    "phone_no": "電話番号",
    "trade_status": "取引状態",
    "trade_stopped_on": "取引停止日",
}
# 省かれたら今の値のままにする項目(空にできないもの)
_KEPT_WHEN_ABSENT = (
    "closing_day_type",
    "invoice_mail_required",
    "lot_on_invoice",
    "consignment_enabled",
    "web_order_enabled",
    "edi_enabled",
)


@dataclass(frozen=True)
class InstitutionCriteria:
    scope: Collection[str] | None
    sort: tuple[tuple[str, bool], ...]
    institution_code: str | None = None
    keyword: str | None = None
    institution_types: tuple[str, ...] = ()
    office_code: str | None = None
    sales_rep_no: str | None = None
    trade_status: str | None = None
    billing_code: str | None = None
    closing_day_type: str | None = None
    consignment_enabled: bool | None = None
    license_from: dt.date | None = None
    license_to: dt.date | None = None


def _check_combination(values: dict, editable: Collection[str] | None = None) -> None:
    errors = MedicalInstitution.inconsistencies(values, editable)
    if errors:
        raise BusinessError("VALIDATION_ERROR", field_errors=[{"field": f, "message": m} for f, m in errors])


def _duplicate(field: str) -> BusinessError:
    return BusinessError("DUPLICATE_KEY", field_errors=[{"field": field, "message": "もう登録されています"}])


class MaintainMedicalInstitution(InstitutionParts):
    def search(self, criteria: InstitutionCriteria, *, page: int, size: int) -> tuple[list[dict], int]:
        with self.uow_factory() as uow:
            total = uow.institutions.count(criteria)
            check_result_limit(total, LIMIT_MESSAGE)
            return uow.institutions.search(criteria, limit=size, offset=(page - 1) * size), total

    def view(self, code: str, *, scope: Collection[str] | None, actor_id: str, client_address: str | None) -> dict:
        """参照の記録を書けなければ、中身を返さない。"""
        require_in_scope(scope, code)
        with self.uow_factory() as uow:
            row = uow.institutions.get(code)
            if row is None:
                raise BusinessError("NOT_FOUND")
            billing = uow.billing_parties.get(row["billing_code"])
            view = {
                "institution": row,
                "destinations": uow.institutions.destinations(code),
                "licenses": uow.institutions.licenses(code),
                "billing": billing,
                "member_count": len(uow.billing_parties.members(billing["billing_code"])),
                "credit_limit": uow.institutions.credit_limit(billing["billing_code"]),
                "consent": uow.institutions.consent(code),
            }
            self._record(uow, (actor_id, client_address), VIEW, FUNCTION, TABLE, code, institution_code=code)
        return view

    def register(self, values: dict, *, actor_id: str, client_address: str | None) -> dict:
        code = values["institution_code"]
        with self.uow_factory() as uow:
            billing = uow.billing_parties.lock(values["billing_code"])
            if billing is None:
                raise BusinessError("MASTER_NOT_FOUND")
            _check_combination(values)
            self._check_masters(uow, values)
            if uow.institutions.get(code) is not None:
                raise _duplicate("institution_code")
            self._check_partner_code(uow, values.get("edi_partner_code"), code)
            self._check_billing_capacity(uow, billing, code)
            sent = values.get("closing_day_type")
            closing = self._closing_for(billing, sent, sent or DEFAULT_CLOSING)
            uow.institutions.insert({**values, "closing_day_type": closing}, Actor(actor_id, FUNCTION))
            self._record(uow, (actor_id, client_address), CREATE, FUNCTION, TABLE, code, institution_code=code)
        return {"institution_code": code, "version": 1}

    def change(
        self,
        code: str,
        version: int,
        values: dict,
        *,
        role_codes: Collection[str],
        actor_id: str,
        client_address: str | None,
    ) -> dict:
        """values の None は「省かれた」。役割で直せる項目は空にし、直せない項目は変えない。"""
        with self.uow_factory() as uow:
            before, billing = self._lock_for_change(uow, code, values)
            if before["version"] != version:
                raise ConcurrencyConflict()
            after = self._merged(before, values, billing, role_codes)
            if MedicalInstitution.forbidden_changes(role_codes, before, after):
                raise BusinessError("FORBIDDEN")
            if billing is None:
                raise BusinessError("MASTER_NOT_FOUND")
            _check_combination(after, MedicalInstitution.editable_fields(role_codes))
            self._check_masters(uow, after, before)
            if after["edi_partner_code"] != before["edi_partner_code"]:
                self._check_partner_code(uow, after["edi_partner_code"], code)
            if after["billing_code"] != before["billing_code"]:
                self._check_billing_capacity(uow, billing, code)
            self._closing_for(billing, after["closing_day_type"], after["closing_day_type"])
            new_version = uow.institutions.update(code, after, version, Actor(actor_id, FUNCTION))
            self._record(
                uow,
                (actor_id, client_address),
                UPDATE,
                FUNCTION,
                TABLE,
                code,
                changed_names(_LABELS, before, after),
                code,
            )
        return {"institution_code": code, "version": new_version}

    @staticmethod
    def _lock_for_change(uow, code: str, values: dict) -> tuple[dict, dict | None]:
        """請求先か締め日区分を変えるときは、請求先 → 医療機関 の順に行を取る(DP-04)。"""
        current = uow.institutions.get(code)
        if current is None:
            raise BusinessError("NOT_FOUND")
        changing = values["billing_code"] != current["billing_code"] or values.get("closing_day_type") not in (
            None,
            current["closing_day_type"],
        )
        read = uow.billing_parties.lock if changing else uow.billing_parties.get
        billing = read(values["billing_code"])
        return uow.institutions.lock(code), billing

    @staticmethod
    def _merged(before: dict, values: dict, billing: dict | None, role_codes: Collection[str]) -> dict:
        allowed = MedicalInstitution.editable_fields(role_codes)
        after = {}
        for name in _LABELS:
            value = values.get(name)
            if value is None and (name in _KEPT_WHEN_ABSENT or name not in allowed):
                value = before[name]
            after[name] = value
        # 締め日区分を省いて法人一括の請求先へ移すときは、請求先の値を写す
        moved = after["billing_code"] != before["billing_code"]
        if (
            values.get("closing_day_type") is None
            and moved
            and ACCOUNTING in role_codes
            and billing is not None
            and billing["billing_type"] == GROUP
        ):
            after["closing_day_type"] = billing["closing_day_type"]
        return after

    @staticmethod
    def _check_masters(uow, values: dict, before: dict | None = None) -> None:
        """値を入れたか変えた参照だけを確かめる。担当営業は在籍の社員(SC-06)。"""

        def changed(name: str) -> bool:
            return values.get(name) is not None and (before is None or values[name] != before[name])

        if changed("office_code") and not uow.institutions.office_exists(values["office_code"]):
            raise BusinessError("MASTER_NOT_FOUND")
        if changed("sales_rep_no"):
            status = uow.institutions.employment_status(values["sales_rep_no"])
            if status is None:
                raise BusinessError("MASTER_NOT_FOUND")
            if status != EMPLOYED:
                raise invalid("sales_rep_no", "在籍の社員を選んでください")

    @staticmethod
    def _check_partner_code(uow, partner_code: str | None, code: str) -> None:
        if partner_code is not None and uow.institutions.edi_partner_taken(partner_code, code):
            raise _duplicate("edi_partner_code")

    @staticmethod
    def _check_billing_capacity(uow, billing: dict, code: str) -> None:
        others = uow.institutions.count_of_billing(billing["billing_code"], code)
        if not BillingParty.can_hold(billing["billing_type"], others + 1):
            raise BusinessError("BILLING_TYPE_MISMATCH")

    @staticmethod
    def _closing_for(billing: dict, sent: str | None, fallback: str) -> str:
        """法人一括の請求先は請求先の値にそろえる。違う値は CLOSING_GROUP_MISMATCH。"""
        if billing["billing_type"] != GROUP:
            return fallback
        if sent is not None and sent != billing["closing_day_type"]:
            raise BusinessError("CLOSING_GROUP_MISMATCH")
        return billing["closing_day_type"]
