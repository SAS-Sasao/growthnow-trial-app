"""要求の入口(MD-28)。OriginGuard・ログインと権限の確認・ResponseHeaders・ClientAddress・想定外の例外。

/api/ の下は権限の表(domain.access.API_PERMISSIONS)の全部の API をここで確かめる。
"""
from __future__ import annotations

import logging
import re
import uuid
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool

from ...application.common import BusinessError, LockTimeout
from ...domain.access import API_PERMISSIONS, ApiPermission
from ...domain.access.role import CONTACT, EMPLOYEE
from ..auth import SessionCookie
from .problem import business_error, log, problem, record_denied

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def _compile() -> list[tuple[str, re.Pattern, ApiPermission]]:
    # 固定の道を、値の入る道より先に当てる
    ordered = sorted(API_PERMISSIONS, key=lambda p: p.path.count("{"))
    return [(p.method, re.compile("^" + re.sub(r"\\\{[^}]*\\\}", "[^/]+", re.escape(p.path)) + "$"), p)
            for p in ordered]


_ROUTES = _compile()


def find_permission(method: str, path: str) -> ApiPermission | None:
    return next((p for m, pattern, p in _ROUTES if m == method and pattern.match(path)), None)


def _origin(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}".lower()


class Gate:
    def __init__(self, *, public_urls: dict[str, str], local: bool):
        self.origins = {user_type: _origin(url) for user_type, url in public_urls.items()}
        self.local = local

    def client_address(self, request: Request) -> str | None:
        """手元は接続元。ほかはロードバランサが足した最後の値。"""
        if not self.local:
            forwarded = request.headers.get("x-forwarded-for", "").split(",")[-1].strip()
            if forwarded:
                return forwarded[:45]
        return request.client.host[:45] if request.client else None

    @staticmethod
    def _sides(path: str) -> tuple[str, ...]:
        if path.startswith("/api/internal/"):
            return (EMPLOYEE,)
        if path.startswith("/api/portal/"):
            return (CONTACT,)
        return (EMPLOYEE, CONTACT)

    def _ordered(self, request: Request, sides: tuple[str, ...]) -> list[str]:
        """両方の口で使う道は、要求の来た画面の口の Cookie だけを見る。

        送り元の分からない読み取り(Origin も Referer も無い)は、両方を見る。
        """
        source = request.headers.get("origin") or request.headers.get("referer") or ""
        came_from = _origin(source) if source else ""
        return [s for s in sides if self.origins.get(s) == came_from] or list(sides)

    def _principal(self, request: Request, sides: tuple[str, ...], *, extend: bool):
        authorize = request.app.state.authorize_request
        for side in self._ordered(request, sides):
            principal = authorize.resolve_session(request.cookies.get(SessionCookie.NAMES[side]), (side,),
                                                  extend=extend)
            if principal is not None:
                return principal
        return None

    def check(self, request: Request):
        """止めるときはエラーの応答を返す。通すときは None。"""
        path, method = request.scope["path"], request.method
        if "%00" in request.url.query or "\x00" in path:
            return problem(request, "VALIDATION_ERROR")
        permission = find_permission(method, path)
        if permission is None:
            return None
        request.state.api_id = permission.api_id
        sides = self._sides(path)

        if method not in SAFE_METHODS:
            allowed = {self.origins[s] for s in sides}
            if request.headers.get("origin", "").lower() not in allowed:
                if not permission.public:
                    principal = self._principal(request, sides, extend=False)
                    if principal is not None:
                        record_denied(request, principal.user.user_id, permission.api_id)
                return problem(request, "FORBIDDEN")
        if permission.public:
            return None

        principal = self._principal(request, sides, extend=True)
        if principal is None:
            return problem(request, "UNAUTHENTICATED")
        request.state.principal = principal
        try:
            request.state.authorization = request.app.state.authorize_request.check(
                principal.user.user_id, permission.api_id,
                password_change_required=principal.password_change_required)
        except BusinessError as error:
            return business_error(request, error)
        return None

    def install(self, app: FastAPI) -> None:
        @app.middleware("http")
        async def gate(request: Request, call_next):
            request.state.correlation_id = str(uuid.uuid4())
            request.state.client_address = self.client_address(request)
            path = request.scope["path"]
            try:
                response = None
                if path.startswith("/api/"):
                    response = await run_in_threadpool(self.check, request)
                if response is None:
                    response = await call_next(request)
            except LockTimeout:
                response = problem(request, "LOCK_TIMEOUT")
            except Exception as exc:  # noqa: BLE001  例外の文は値を含みうるので、種類だけをログに出す
                log.error("想定外の例外（%s correlation_id=%s）", type(exc).__name__,
                          request.state.correlation_id)
                response = problem(request, "INTERNAL_ERROR")
            headers = response.headers
            headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
            headers["X-Content-Type-Options"] = "nosniff"
            headers["Cache-Control"] = "no-store"
            if not self.local:
                headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            return response


class DropQueryString(logging.Filter):
    """アクセスログに検索の値や受け渡しの値を残さない。"""

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) == 5 and isinstance(args[2], str):
            record.args = (*args[:2], args[2].split("?", 1)[0], *args[3:])
        return True
