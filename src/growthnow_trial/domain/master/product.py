"""商品(EN-018)の決まり。"""

from __future__ import annotations

from dataclasses import dataclass

SALES_STATUSES = ("販売中", "販売終了")
DISCONTINUED = SALES_STATUSES[1]
HIGHLY_CONTROLLED_RANK = 3  # 医療機器分類の管理段階: 高度管理医療機器(EN-015)


@dataclass(frozen=True)
class Product:
    product_code: str
    units_per_sales_unit: int
    gtin: str | None = None
    lot_managed: bool = True

    def to_minimum_unit(self, quantity: int) -> int:
        """販売単位の数量を最小単位の数量にする。"""
        return quantity * self.units_per_sales_unit

    def lacks_required_gtin(self, class_rank: int) -> bool:
        """高度管理医療機器は GS1 バーコード番号が要る(FN-034)。"""
        return class_rank >= HIGHLY_CONTROLLED_RANK and not self.gtin

    @staticmethod
    def lacks_discontinued_date(sales_status: str, discontinued_on) -> bool:
        """販売終了は販売終了日が要る(SC-07)。"""
        return sales_status == DISCONTINUED and discontinued_on is None

    @property
    def needs_lotless_row(self) -> bool:
        """ロット番号を管理しない商品は「ロットなし」のロットの行を 1 つ持つ(EN-021)。"""
        return not self.lot_managed
