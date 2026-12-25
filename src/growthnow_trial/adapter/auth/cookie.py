"""セッションの Cookie。社内向けと医療機関向けで分ける(HttpOnly・Secure・SameSite=Lax。ADR-005)。

30 分の期限はサーバの側(セッションの行)で切る。
"""
from __future__ import annotations

import secrets

from ...domain.access.role import CONTACT, EMPLOYEE


class SessionCookie:
    NAMES = {EMPLOYEE: "sid_internal", CONTACT: "sid_portal"}

    @staticmethod
    def new_id() -> str:
        return secrets.token_urlsafe(32)  # 256 ビット(DC-191)

    @classmethod
    def set(cls, response, user_type: str, session_id: str) -> None:
        response.set_cookie(cls.NAMES[user_type], session_id, httponly=True, secure=True, samesite="lax",
                            path="/")

    @classmethod
    def clear(cls, response, user_type: str) -> None:
        response.delete_cookie(cls.NAMES[user_type], httponly=True, secure=True, samesite="lax", path="/")
