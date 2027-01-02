"""医療機関の決まり(FN-032・DC-179・DC-192・DC-193)。"""

from __future__ import annotations

from collections.abc import Collection, Mapping

from ..access_codes import ACCOUNTING, IT_ADMIN, SALES_ADMIN

HOSPITAL = "病院"
INSTITUTION_TYPES = (HOSPITAL, "診療所", "調剤薬局")
CLOSING_DAYS = ("月末", "20日", "25日")
DEFAULT_CLOSING = CLOSING_DAYS[0]
TRADING, TRADE_STOPPED = "取引中", "取引停止"
TRADE_STATUSES = (TRADING, TRADE_STOPPED)

# 区画ごとの項目(SC-06)。版と医療機関コードは含めない
BASIC_FIELDS = (
    "institution_name",
    "institution_name_kana",
    "institution_type",
    "office_code",
    "sales_rep_no",
    "postal_code",
    "address",
    "phone_no",
    "consignment_enabled",
    "trade_status",
    "trade_stopped_on",
)
WEB_FIELDS = ("web_order_enabled", "edi_enabled", "edi_partner_code")
BILLING_FIELDS = ("billing_code", "closing_day_type", "invoice_mail_required", "lot_on_invoice")
_EDITABLE = {SALES_ADMIN: BASIC_FIELDS + WEB_FIELDS, ACCOUNTING: BILLING_FIELDS, IT_ADMIN: WEB_FIELDS}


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

    @staticmethod
    def inconsistencies(values: Mapping, editable: Collection[str] | None = None) -> list[tuple[str, str]]:
        """項目の組み合わせの誤り(項目, 理由)。

        editable を渡すと、その項目を直せる人の操作だけを止める(古い行の値で関係の無い変更を止めない)。
        """
        found = []
        if values.get("consignment_enabled") and values.get("institution_type") != HOSPITAL:
            found.append(("consignment_enabled", "預託在庫を置けるのは病院だけです"))
        if values.get("trade_status") == TRADE_STOPPED and not values.get("trade_stopped_on"):
            found.append(("trade_stopped_on", "取引停止のときは入れてください"))
        return [(name, reason) for name, reason in found if editable is None or name in editable]

    @classmethod
    def can_add_destination(cls, current_count: int) -> bool:
        return current_count < cls.MAX_DESTINATIONS
