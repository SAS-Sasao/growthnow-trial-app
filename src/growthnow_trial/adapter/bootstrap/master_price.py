"""組み立て: 商品・契約単価。"""
from __future__ import annotations

from dataclasses import dataclass

from ...application.master_app.reader import UnitPriceSource
from .shared import Shared


@dataclass(frozen=True)
class PriceCases:
    """ルータに渡すユースケースと、MasterReader の単価の実装。"""

    price_reader: UnitPriceSource | None = None


def compose(shared: Shared) -> PriceCases:
    return PriceCases()
