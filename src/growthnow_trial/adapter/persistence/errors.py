"""DB の例外を、処理の流れの例外に読み替える。"""

from __future__ import annotations

from sqlalchemy.exc import DBAPIError

from ...application.common import DuplicateKey, LockTimeout


def translate(exc: BaseException) -> Exception | None:
    """読み替える例外が無ければ None。"""
    if not isinstance(exc, DBAPIError):
        return None
    state = getattr(exc.orig, "sqlstate", None)
    if state in ("55P03", "40P01"):  # 待ちの上限・行き詰まり(もう一度の操作で通る)
        return LockTimeout()
    if state == "23505":
        return DuplicateKey()
    return None
