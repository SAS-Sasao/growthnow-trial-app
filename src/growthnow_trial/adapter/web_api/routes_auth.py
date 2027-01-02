"""ログイン・ログアウト・自分の情報・パスワード・ヘルプ(API-077〜084・102〜104・112・113)。"""

from __future__ import annotations

from urllib.parse import quote

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse

from ...application.common import BusinessError, ConcurrencyConflict, LockTimeout
from ...domain.access.role import CONTACT, EMPLOYEE
from ..auth import SessionCookie
from . import schemas
from .problem import log

RESET_ACCEPTED = (
    "登録のあるログイン ID には、再設定の案内をメールで送りました。メールのリンクは 30 分以内に 1 回だけ使えます"
)
_SIDES = (("internal", EMPLOYEE), ("portal", CONTACT))


def _previous_sessions(request: Request) -> dict[str, str | None]:
    """同じブラウザに残っている Cookie のセッション ID(ログインし直しで前の行を消す)。"""
    return {user_type: request.cookies.get(name) for user_type, name in SessionCookie.NAMES.items()}


def build_router(cases, *, local_login: bool) -> APIRouter:
    router = APIRouter()

    def callback(request: Request):
        try:
            result = cases.login.by_callback(
                dict(request.query_params), request.state.client_address, _previous_sessions(request)
            )
        except BusinessError as error:
            if error.code == "OPERATION_LOG_FAILED":
                log.error("操作の記録を残せないためログインを取り消した")
            return RedirectResponse(f"/login?reason={quote(error.code)}", status_code=302)
        except LockTimeout:
            return RedirectResponse("/login?reason=LOCK_TIMEOUT", status_code=302)
        except ConcurrencyConflict:
            return RedirectResponse("/login?reason=VERSION_CONFLICT", status_code=302)
        response = RedirectResponse(result.redirect_to, status_code=302)
        SessionCookie.set(response, result.user_type, result.session_id)
        return response

    def start_login():
        # 本番の認証の画面への送り出しは本番の環境を作る段で作る(DC-190)。今はログインの画面へ戻す
        return RedirectResponse("/login", status_code=302)

    def add_side(prefix: str, user_type: str) -> None:
        def logout(request: Request, body: schemas.Logout | None = None):
            principal = request.state.principal
            cases.logout.run(
                principal.user.user_id,
                principal.session_hash,
                body.reason if body else None,
                request.state.client_address,
            )
            response = Response(status_code=204)
            SessionCookie.clear(response, user_type)
            return response

        def me(request: Request):
            principal = request.state.principal
            result = cases.me.run(principal.user.user_id)
            result["session_expires_at"] = principal.expires_at.isoformat()
            result["password_change_required"] = principal.password_change_required
            return {key: value for key, value in result.items() if value is not None}

        router.add_api_route(f"/api/{prefix}/auth/login", start_login, methods=["GET"])
        router.add_api_route(f"/api/{prefix}/auth/callback", callback, methods=["GET"])
        router.add_api_route(f"/api/{prefix}/auth/logout", logout, methods=["POST"], status_code=204)
        router.add_api_route(f"/api/{prefix}/me", me, methods=["GET"])

    for prefix, user_type in _SIDES:
        add_side(prefix, user_type)

    if local_login:

        @router.post("/api/auth/local/login")
        def login(body: schemas.LocalLogin, request: Request):
            result = cases.login.by_password(
                body.login_id, body.password, request.state.client_address, _previous_sessions(request)
            )
            response = JSONResponse({"redirect_to": result.redirect_to})
            SessionCookie.set(response, result.user_type, result.session_id)
            return response

    @router.post("/api/auth/password-reset", status_code=202)
    def request_reset(body: schemas.ResetRequest, request: Request):
        cases.request_reset.run(body.login_id, request.state.client_address)
        return {"message": RESET_ACCEPTED}

    @router.post("/api/auth/password-reset/confirm", status_code=204)
    def confirm_reset(body: schemas.ResetConfirm, request: Request):
        cases.set_password.run(body.token, body.new_password, request.state.client_address)
        return Response(status_code=204)

    @router.post("/api/auth/password", status_code=204)
    def change_password(body: schemas.PasswordChange, request: Request):
        principal = request.state.principal
        cases.change_password.run(
            principal.user.user_id,
            principal.session_hash,
            body.current_password,
            body.new_password,
            request.state.client_address,
        )
        return Response(status_code=204)

    @router.get("/api/help")
    def help_page(request: Request):
        return cases.help.run(request.state.principal.user.user_id)

    return router
