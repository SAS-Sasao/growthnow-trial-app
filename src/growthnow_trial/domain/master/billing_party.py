"""請求先の決まり(FN-047・DC-118・DC-179・DC-192)。"""

from __future__ import annotations

GROUP = "法人一括"
SINGLE = "医療機関ごと"
BILLING_TYPES = (SINGLE, GROUP)


class BillingParty:
    @staticmethod
    def closing_fits(billing_type: str, closing_day_type: str | None) -> bool:
        """締め日区分は法人一括では必須、医療機関ごとでは空。"""
        return (closing_day_type is not None) == (billing_type == GROUP)

    @staticmethod
    def can_hold(billing_type: str, institution_count: int) -> bool:
        """医療機関ごとの請求先に結び付けられる医療機関は 1 つ。"""
        return billing_type != SINGLE or institution_count <= 1
