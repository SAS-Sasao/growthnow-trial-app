"""組み立て: 医療機関・請求先・短期限品了承。"""
from __future__ import annotations

from dataclasses import dataclass

from .shared import Shared


@dataclass(frozen=True)
class PartyCases:
    """ルータに渡すユースケース。"""


def compose(shared: Shared) -> PartyCases:
    return PartyCases()
