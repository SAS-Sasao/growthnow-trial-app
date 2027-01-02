"""ほかの業務の処理がマスタを読む口(MasterReader)。

単価は商品・単価の処理、稼働日は営業日カレンダーの処理が実装して、組み立てで渡す。
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class UnitPrice:
    """RL-01 の結果。当たる単価が無ければ両方 None。"""

    price: Decimal | None
    price_type: str | None  # "契約単価" | "標準単価"


class UnitPriceSource(Protocol):
    def unit_price(self, institution_code: str, product_code: str, on: dt.date) -> UnitPrice: ...


class CenterCalendarSource(Protocol):
    def is_center_operating(self, center_code: str, on: dt.date) -> bool: ...


class MasterReader:
    def __init__(self, prices: UnitPriceSource | None, calendar: CenterCalendarSource | None):
        self.prices = prices
        self.calendar = calendar

    def unit_price(self, institution_code: str, product_code: str, on: dt.date) -> UnitPrice:
        return self.prices.unit_price(institution_code, product_code, on)

    def is_center_operating(self, center_code: str, on: dt.date) -> bool:
        return self.calendar.is_center_operating(center_code, on)
