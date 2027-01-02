"""仮のパスワードと再設定の案内の期限・回数の決まり(DC-188)。"""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable

TEMPORARY_LIFETIME = dt.timedelta(days=7)
RESET_LIFETIME = dt.timedelta(minutes=30)
RESET_WINDOW = dt.timedelta(hours=1)
RESET_LIMIT = 5


def temporary_expired(issued_at: dt.datetime | None, now: dt.datetime) -> bool:
    """仮のパスワードは発行から 7 日たった時から使えない。"""
    return issued_at is not None and now >= issued_at + TEMPORARY_LIFETIME


def recent_reset_requests(sent_at: Iterable[dt.datetime], now: dt.datetime) -> list[dt.datetime]:
    """直前の 1 時間に送った案内。"""
    return [t for t in sent_at if now - t < RESET_WINDOW]


def may_send_reset(recent: list[dt.datetime]) -> bool:
    return len(recent) < RESET_LIMIT
