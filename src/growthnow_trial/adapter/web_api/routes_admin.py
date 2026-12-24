"""利用者と権限の管理・操作記録の照会(API-086〜094・105・106)。"""
from __future__ import annotations

import csv
import datetime as dt
import io

from fastapi import APIRouter, Query, Request, Response

from ...application.access_app import USER_SORT_KEYS, UserCriteria
from ...application.audit_app import LOG_SORT_KEYS, LogCriteria
from ...application.common import JST, invalid
from ...domain.access.role import CONTACT, EMPLOYEE
from ...domain.access.user import ACTIVE, SUSPENDED
from ...domain.audit import OPERATION_KINDS, RESULTS
from . import schemas

# CSV の見出しは画面(SC-23)の項目の名前
LOG_CSV = (("操作日時", "operated_at"), ("利用者", "user_id"), ("入力ログイン ID", "login_id_input"),
           ("操作種別", "operation_type"), ("結果", "result"), ("機能 ID", "function_id"),
           ("対象データ", "target_table"), ("対象キー", "target_key"), ("操作内容", "operation_detail"),
           ("接続元", "client_address"))


def _sort(value: str | None, allowed: tuple[str, ...], default):
    """"-operated_at,log_no" の形。先頭の - は降順。"""
    if not value:
        return default
    result = []
    for part in value.split(","):
        name = part.strip().lstrip("-")
        if name not in allowed:
            raise invalid("sort", "使えない並び順です")
        result.append((name, part.strip().startswith("-")))
    return tuple(result)


def _choice(field: str, value: str | None, allowed: tuple[str, ...]) -> None:
    """区分の検索条件。指定が無い(空を含む)か、決まった値のどれか。"""
    if value and value not in allowed:
        raise invalid(field, "使えない値です")


def _aware(value: dt.datetime | None) -> dt.datetime | None:
    return value.replace(tzinfo=JST) if value and value.tzinfo is None else value


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, dt.datetime):
        return value.astimezone(JST).strftime("%Y-%m-%d %H:%M:%S")
    text = str(value)
    # 表計算の式として実行されないようにする
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r", "\n") else text


def build_router(cases) -> APIRouter:
    router = APIRouter()

    def actor(request: Request) -> dict:
        return {"actor_id": request.state.principal.user.user_id, "client_address": request.state.client_address}

    @router.get("/api/internal/users")
    def search_users(request: Request, user_type: str | None = None, keyword: str | None = Query(None, max_length=254),
                     role_code: str | None = None, user_status: str | None = None,
                     institution_code: str | None = None, office_code: str | None = None,
                     last_login_at_from: dt.datetime | None = None, last_login_at_to: dt.datetime | None = None,
                     page: int = Query(1, ge=1, le=100_000), size: int = Query(50, ge=1, le=100),
                     sort: str | None = None):
        start, end = _aware(last_login_at_from), _aware(last_login_at_to)
        if start and end and start > end:
            raise invalid("last_login_at_to", "開始より後の日時を入れてください")
        _choice("user_type", user_type, (EMPLOYEE, CONTACT))
        _choice("user_status", user_status, (ACTIVE, SUSPENDED))
        criteria = UserCriteria(
            user_type=user_type, keyword=keyword, role_code=role_code, user_status=user_status,
            institution_code=institution_code, office_code=office_code, last_login_at_from=start,
            last_login_at_to=end, sort=_sort(sort, USER_SORT_KEYS, (("user_type", False), ("login_id", False))))
        rows, total = cases.users.search(criteria, page=page, size=size, **actor(request))
        keys = ("user_id", "user_type", "login_id", "user_status", "last_login_at", "display_name", "roles",
                "locked")
        items = [{k: row[k] for k in keys if row.get(k) is not None} for row in rows]
        return {"items": items, "page": page, "size": size, "total": total}

    @router.post("/api/internal/users", status_code=201)
    def register_user(body: schemas.UserRegister, request: Request):
        return cases.users.register(body.model_dump(exclude_none=True), **actor(request))

    @router.get("/api/internal/users/{user_id}")
    def view_user(user_id: str, request: Request):
        return _user_view(cases.users.view(user_id, **actor(request)))

    @router.put("/api/internal/users/{user_id}")
    def update_user(user_id: str, body: schemas.UserUpdate, request: Request):
        return cases.users.update(user_id, body.model_dump(exclude_unset=True), **actor(request))

    @router.put("/api/internal/users/{user_id}/roles")
    def assign_roles(user_id: str, body: schemas.RoleAssign, request: Request):
        return cases.users.assign_roles(user_id, body.version, body.role_codes, **actor(request))

    @router.post("/api/internal/users/{user_id}/suspend")
    def suspend(user_id: str, body: schemas.Suspend, request: Request):
        return cases.users.suspend(user_id, body.version, body.suspended_on, **actor(request))

    @router.post("/api/internal/users/{user_id}/resume")
    def resume(user_id: str, body: schemas.VersionOnly, request: Request):
        return cases.users.resume(user_id, body.version, **actor(request))

    @router.post("/api/internal/users/{user_id}/temporary-password")
    def temporary_password(user_id: str, body: schemas.VersionOnly, request: Request):
        return cases.temporary_password.run(user_id, body.version, **actor(request))

    @router.post("/api/internal/users/{user_id}/unlock")
    def unlock(user_id: str, body: schemas.VersionOnly, request: Request):
        return cases.unlock.run(user_id, body.version, **actor(request))

    @router.get("/api/internal/roles")
    def roles():
        return {"items": [{"role_code": r.role_code, "role_name": r.role_name, "user_type": r.user_type,
                           "role_description": r.role_description} for r in cases.users.roles()]}

    @router.get("/api/internal/operation-logs")
    def operation_logs(request: Request, operated_at_from: dt.datetime | None = None,
                       operated_at_to: dt.datetime | None = None, user_id: str | None = None,
                       operation_type: str | None = None, function_id: str | None = None,
                       target_table: str | None = None, target_key: str | None = None,
                       client_address: str | None = None, result: str | None = None,
                       page: int = Query(1, ge=1, le=100_000), size: int = Query(50, ge=1, le=100),
                       sort: str | None = None, format: str = Query("json", pattern="^(json|csv)$")):
        start, end = _aware(operated_at_from), _aware(operated_at_to)
        if start and end and start > end:
            raise invalid("operated_at_to", "開始より後の日時を入れてください")
        types = tuple(t for value in request.query_params.getlist("operation_type") for t in value.split(",") if t)
        for value in types:
            _choice("operation_type", value, OPERATION_KINDS)
        _choice("result", result, RESULTS)
        criteria = LogCriteria(
            operated_at_from=start, operated_at_to=end, user_id=user_id, operation_types=types,
            function_id=function_id, target_table=target_table, target_key=target_key,
            client_address=client_address, result=result,
            sort=_sort(sort, LOG_SORT_KEYS, (("operated_at", True), ("log_no", True))))
        as_csv = format == "csv"
        rows, total = cases.logs.search(criteria, page=page, size=size, as_csv=as_csv, **actor(request))
        if as_csv:
            buffer = io.StringIO()
            writer = csv.writer(buffer)
            writer.writerow([title for title, _ in LOG_CSV])
            writer.writerows([_cell(row[column]) for _, column in LOG_CSV] for row in rows)
            return Response(buffer.getvalue().encode("utf-8-sig"), media_type="text/csv; charset=utf-8",
                            headers={"Content-Disposition": 'attachment; filename="operation-logs.csv"'})
        items = [{key: (value.astimezone(JST).isoformat() if isinstance(value, dt.datetime) else value)
                  for key, value in row.items() if value is not None} for row in rows]
        return {"items": items, "page": page, "size": size, "total": total}

    return router


def _pick(source: dict, keys: tuple[str, ...]) -> dict:
    return {key: source[key] for key in keys if source.get(key) is not None}


def _user_view(view: dict) -> dict:
    user, profile, status = view["user"], view["profile"], view["status"]
    result = {"user_id": user.user_id, "user_type": user.user_type, "login_id": user.login_id,
              "mfa_required": user.mfa_required, "user_status": user.user_status, "version": user.version,
              "roles": view["roles"], "locked": bool(status["locked"]),
              "password_managed": bool(status["password_managed"])}
    optional = {"employee_no": user.employee_no, "contact_no": user.contact_no,
                "suspended_on": user.suspended_on, "last_login_at": user.last_login_at,
                "locked_until": status.get("locked_until") if status["locked"] else None}
    result.update({key: value for key, value in optional.items() if value is not None})
    if user.is_contact:
        result["contact"] = _pick(profile, ("contact_status", "institution_code", "institution_name",
                                            "contact_name", "department_name", "email", "invoice_recipient"))
    else:
        result["employee"] = _pick(profile, ("employment_status", "retired_on", "employee_name", "office_code",
                                             "email"))
    return result
