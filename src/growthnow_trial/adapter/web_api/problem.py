"""エラーの応答(MD-28 の ProblemDetailsHandler。openapi の Problem の形)。"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from ...application.common import MESSAGES, BusinessError, ConcurrencyConflict, DuplicateKey, LockTimeout

log = logging.getLogger("growthnow_trial.web")

STATUS = {
    "VALIDATION_ERROR": 400,
    "UNAUTHENTICATED": 401,
    "LOGIN_FAILED": 401,
    "FORBIDDEN": 403,
    "ACCOUNT_SUSPENDED": 403,
    "PASSWORD_CHANGE_REQUIRED": 403,
    "NOT_FOUND": 404,
    "VERSION_CONFLICT": 409,
    "DUPLICATE_KEY": 409,
    "ACCOUNT_LOCKED": 423,
    "LOCK_TIMEOUT": 503,
    "OPERATION_LOG_FAILED": 500,
    "INTERNAL_ERROR": 500,
    "MASTER_NOT_FOUND": 422,
    "ROLE_NOT_ALLOWED": 422,
    "RESULT_LIMIT_OVER": 422,
    "PASSWORD_POLICY_VIOLATION": 422,
    "CURRENT_PASSWORD_MISMATCH": 422,
    "RESET_TOKEN_INVALID": 422,
    "MAIL_NOT_REGISTERED": 422,
    "DESTINATION_LIMIT_OVER": 422,
    "GTIN_REQUIRED": 422,
    "PRICE_NOT_EDITABLE": 422,
    "NOT_PENDING_APPROVAL": 422,
    "BILLING_TYPE_MISMATCH": 422,
    "CLOSING_GROUP_MISMATCH": 422,
    "PRICE_PERIOD_OVERLAP": 422,
}


def problem(
    request: Request, code: str, message: str | None = None, errors: list[dict[str, str]] | None = None
) -> JSONResponse:
    status = STATUS.get(code, 500)
    message = message or MESSAGES.get(code, code)
    body = {
        "type": "about:blank",
        "title": message,
        "status": status,
        "code": code,
        "detail": message,
        "errors": errors or [],
        "correlation_id": getattr(request.state, "correlation_id", ""),
    }
    return JSONResponse(body, status_code=status, media_type="application/problem+json")


def record_denied(request: Request, user_id: str, api_id: str) -> None:
    """権限の拒否を操作記録に残す。残せなくても 403 は返し、ログに 1 件出す。"""
    try:
        request.app.state.authorize_request.record_denied(user_id, api_id, request.state.client_address)
    except Exception as exc:  # noqa: BLE001
        log.error("拒否の操作記録を残せなかった（%s %s）", api_id, type(exc).__name__)


def business_error(request: Request, error: BusinessError) -> JSONResponse:
    if error.code == "OPERATION_LOG_FAILED" and not error.logged:
        log.error("操作の記録を残せないため処理を取り消した（correlation_id=%s）", request.state.correlation_id)
    if error.code == "FORBIDDEN":
        principal = getattr(request.state, "principal", None)
        api_id = getattr(request.state, "api_id", None)
        if principal is not None and api_id is not None:
            record_denied(request, principal.user.user_id, api_id)
    return problem(request, error.code, error.message, error.field_errors)


_VALIDATION_MESSAGES = {"missing": "必須です", "string_too_short": "入力してください", "string_too_long": "長すぎます"}


def register_handlers(app: FastAPI) -> None:
    # 同期の関数にして、DB を使う記録はスレッドで動かす
    app.add_exception_handler(BusinessError, business_error)
    app.add_exception_handler(ConcurrencyConflict, lambda request, _: problem(request, "VERSION_CONFLICT"))
    app.add_exception_handler(LockTimeout, lambda request, _: problem(request, "LOCK_TIMEOUT"))
    app.add_exception_handler(DuplicateKey, lambda request, _: problem(request, "DUPLICATE_KEY"))

    def invalid_request(request: Request, error: RequestValidationError):
        # 入力の値は応答にもログにも写さない
        errors = [
            {
                "field": ".".join(str(p) for p in item["loc"][1:]) or str(item["loc"][0]),
                "message": _VALIDATION_MESSAGES.get(item["type"], "形が違います"),
            }
            for item in error.errors()
        ]
        return problem(request, "VALIDATION_ERROR", errors=errors)

    def http_error(request: Request, error: HTTPException):
        if error.status_code in (404, 405):
            return problem(request, "NOT_FOUND")
        return problem(request, "VALIDATION_ERROR" if error.status_code < 500 else "INTERNAL_ERROR")

    app.add_exception_handler(RequestValidationError, invalid_request)
    app.add_exception_handler(HTTPException, http_error)
