"""単価の版の決まり(DC-182)。標準単価の追加と契約単価の承認で同じ。"""
from __future__ import annotations

import datetime as dt
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from .validity_period import ValidityPeriod


@dataclass(frozen=True)
class StandardPrice:
    product_code: str
    period: ValidityPeriod
    price: Decimal


class PeriodOverlap(Exception):
    """新しい版の適用開始日と同じ日か、それより後に始まる版がある。"""


def periods_to_close(periods: Iterable[ValidityPeriod], new_start: dt.date) -> list[ValidityPeriod]:
    """新しい開始日の前日で閉じる版を開始日の順に返す。

    閉じるのは、新しい開始日より前に始まり終了日が新しい開始日以後の版だけ(終わった版は変えない)。
    """
    ordered = sorted(periods, key=lambda p: p.start)
    if any(p.start >= new_start for p in ordered):
        raise PeriodOverlap()
    return [p for p in ordered if p.end >= new_start]


def day_before(day: dt.date) -> dt.date:
    return day - dt.timedelta(days=1)
