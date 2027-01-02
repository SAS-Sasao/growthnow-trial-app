"""契約単価(EN-020)の状態の決まりと、単価適用(RL-01)。"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .validity_period import ValidityPeriod

ENTERED, APPROVED, REJECTED = "入力", "承認", "差し戻し"
APPROVAL_STATUSES = (ENTERED, APPROVED, REJECTED)
CONTRACT_PRICE_TYPE, STANDARD_PRICE_TYPE = "契約単価", "標準単価"


@dataclass(frozen=True)
class ContractPrice:
    institution_code: str
    product_code: str
    period: ValidityPeriod
    price: Decimal
    status: str = ENTERED

    @property
    def editable(self) -> bool:
        """承認した行は直せない。"""
        return self.status != APPROVED

    @property
    def pending(self) -> bool:
        """承認と差し戻しができるのは入力の行だけ。"""
        return self.status == ENTERED


def choose_unit_price(contract: Decimal | None, standard: Decimal | None) -> tuple[Decimal | None, str | None]:
    """RL-01。判定日に当たる承認した契約単価が先、無ければ標準単価、どちらも無ければ当てない。"""
    if contract is not None:
        return contract, CONTRACT_PRICE_TYPE
    if standard is not None:
        return standard, STANDARD_PRICE_TYPE
    return None, None
