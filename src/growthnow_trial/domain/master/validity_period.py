"""有効期間(始め・終わり)。終わりの無い期間の終わりは 9999-12-31 で持つ(DC-182)。"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

OPEN_END = dt.date(9999, 12, 31)


@dataclass(frozen=True)
class ValidityPeriod:
    """始めと終わりは、どちらもその日を含む。end に None を渡すと終わり無し。"""

    start: dt.date
    end: dt.date = OPEN_END

    def __post_init__(self):
        if self.end is None:
            object.__setattr__(self, "end", OPEN_END)
        if self.end < self.start:
            raise ValueError("終わりが始めより前")

    @property
    def open_ended(self) -> bool:
        return self.end == OPEN_END

    @property
    def shown_end(self) -> dt.date | None:
        """応答に出す終わり。終わり無しは None。"""
        return None if self.open_ended else self.end

    def contains(self, day: dt.date) -> bool:
        return self.start <= day <= self.end

    def overlaps(self, other: "ValidityPeriod") -> bool:
        return self.start <= other.end and other.start <= self.end
