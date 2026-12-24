"""悲観ロック(DP-04・DP-05)。

行を待つのは接続の lock_timeout 5 秒まで(engine.py)で、超えたら LockTimeout。
表をまたぐときは 請求先 → 医療機関 → そのほか の順に、呼ぶ側が取る。
"""
from __future__ import annotations

import contextlib
import hashlib
from collections.abc import Sequence

from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError

from .errors import translate
from .query import identifier, key_condition, key_params


class RowLocker:
    @staticmethod
    def lock(session, table: str, key: dict) -> dict | None:
        """主キーの 1 行を FOR UPDATE で取る。無ければ None。"""
        rows = RowLocker.lock_all(session, table, key, order_by=tuple(key))
        return rows[0] if rows else None

    @staticmethod
    def lock_all(session, table: str, key: dict, *, order_by: Sequence[str]) -> list[dict]:
        """key に当たる行を、order_by(主キー)の昇順に FOR UPDATE で取る。"""
        order = ", ".join(identifier(name) for name in order_by)
        statement = text(f"SELECT * FROM {identifier(table)} WHERE {key_condition(key)} "
                         f"ORDER BY {order} FOR UPDATE")
        try:
            return [dict(row) for row in session.execute(statement, key_params(key)).mappings()]
        except DBAPIError as error:
            translated = translate(error)
            if translated is None:
                raise
            raise translated from None


def job_lock_key(job_id: str) -> int:
    """ジョブのアドバイザリロックの鍵(符号付き 64 ビット)。"""
    return int.from_bytes(hashlib.sha256(f"job:{job_id}".encode()).digest()[:8], "big", signed=True)


class AdvisoryJobLock:
    def __init__(self, engine: Engine):
        self.engine = engine

    @contextlib.contextmanager
    def hold(self, job_id: str):
        """取れたら True を渡す。抜けるときに放す。"""
        key = {"key": job_lock_key(job_id)}
        with self.engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            got = conn.execute(text("SELECT pg_try_advisory_lock(:key)"), key).scalar()
            try:
                yield got
            finally:
                if got:
                    conn.execute(text("SELECT pg_advisory_unlock(:key)"), key)
