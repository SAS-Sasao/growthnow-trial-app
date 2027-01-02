"""税区分の版(適用期間)。同じ税区分コードの版の期間は重ねない(DC-177・DC-189)。"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .validity_period import ValidityPeriod


@dataclass(frozen=True)
class TaxType:
    tax_code: str
    period: ValidityPeriod

    @staticmethod
    def overlapping(versions: Iterable["TaxType"]) -> set["TaxType"]:
        """期間がほかの版と重なる版。"""
        found: set[TaxType] = set()
        latest: TaxType | None = None  # 同じコードの中で、終わりが一番遅い版
        for version in sorted(versions, key=lambda v: (v.tax_code, v.period.start)):
            if latest is None or latest.tax_code != version.tax_code:
                latest = version
                continue
            if latest.period.overlaps(version.period):
                found.update((latest, version))
            if version.period.end > latest.period.end:
                latest = version
        return found
