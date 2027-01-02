"""販売許可の期限の知らせ(RL-02 の R7・R8)。"""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable
from dataclasses import dataclass

NOTICE_DAYS = 60


@dataclass(frozen=True)
class ExpiringLicense:
    """医療機関と許可種別ごとの、一番遅い有効期限の許可。"""

    institution_code: str
    license_type_code: str
    valid_to: dt.date
    sales_rep_no: str | None


def notice_limit(on: dt.date) -> dt.date:
    """有効期限がこの日以前の許可を一覧に載せる(端を含む。切れたものも載せる)。"""
    return on + dt.timedelta(days=NOTICE_DAYS)


def expired_first(licenses: Iterable[ExpiringLicense]) -> list[ExpiringLicense]:
    """有効期限の早い順(期限切れが先になる)。"""
    return sorted(licenses, key=lambda x: (x.valid_to, x.institution_code, x.license_type_code))
