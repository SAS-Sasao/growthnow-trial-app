"""医療機関の決まり(FN-032・DC-179・DC-192・DC-193)。"""
from __future__ import annotations

from collections.abc import Collection, Mapping

from ..access.role import ACCOUNTING, IT_ADMIN, SALES_ADMIN

# 区画ごとの項目(SC-06)。版と医療機関コードは含めない
BASIC_FIELDS = ("institution_name", "institution_name_kana", "institution_type", "office_code", "sales_rep_no",
                "postal_code", "address", "phone_no", "consignment_enabled", "trade_status", "trade_stopped_on")
WEB_FIELDS = ("web_order_enabled", "edi_enabled", "edi_partner_code")
BILLING_FIELDS = ("billing_code", "closing_day_type", "invoice_mail_required", "lot_on_invoice")
_EDITABLE = {SALES_ADMIN: BASIC_FIELDS + WEB_FIELDS, ACCOUNTING: BILLING_FIELDS, IT_ADMIN: WEB_FIELDS}

DEFAULT_CLOSING = "月末"


class MedicalInstitution:
    MAX_DESTINATIONS = 40

    @staticmethod
    def editable_fields(role_codes: Collection[str]) -> frozenset[str]:
        """役割が 2 つ以上あるときは広い方。"""
        return frozenset(name for role in role_codes for name in _EDITABLE.get(role, ()))

    @staticmethod
    def forbidden_changes(role_codes: Collection[str], before: Mapping, after: Mapping) -> list[str]:
        """役割で直せないのに、今と違う値になる項目。"""
        allowed = MedicalInstitution.editable_fields(role_codes)
        return [name for name, value in after.items() if name not in allowed and value != before.get(name)]

    @classmethod
    def can_add_destination(cls, current_count: int) -> bool:
        return current_count < cls.MAX_DESTINATIONS
