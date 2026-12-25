"""続けて失敗したときのロック(NF-46・DC-106)。回数と時刻の保存は IdentityProvider の実装が持つ。"""
from __future__ import annotations

import datetime as dt

MAX_FAILURES = 5
LOCK_PERIOD = dt.timedelta(minutes=15)


class LoginLockPolicy:
    @staticmethod
    def is_locked(locked_until: dt.datetime | None, now: dt.datetime) -> bool:
        return locked_until is not None and now < locked_until

    @staticmethod
    def register_failure(failures: int, locked_until: dt.datetime | None,
                         now: dt.datetime) -> tuple[int, dt.datetime | None]:
        """失敗を 1 回足した後の (回数, ロックが解ける時刻)。前のロックが解けていれば数え直す。"""
        if locked_until is not None and now >= locked_until:
            failures, locked_until = 0, None
        failures += 1
        if failures >= MAX_FAILURES:
            locked_until = now + LOCK_PERIOD
        return failures, locked_until
