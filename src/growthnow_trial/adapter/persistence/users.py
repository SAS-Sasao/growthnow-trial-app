"""利用者・役割・セッション(SqlUserRepository)。"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import text

from ...application.access_app.ports import UserCriteria
from ...application.common import Actor
from ...domain.access import Role, User
from .query import like_contains, order_by
from .rows import delete_row, insert_row, update_row

_USER_COLUMNS = (
    "user_id, user_type, employee_no, contact_no, login_id, user_status, version, mfa_required, "
    "suspended_on, last_login_at"
)
_SEARCH_FROM = (
    " FROM app_user u LEFT JOIN employee e ON e.employee_no = u.employee_no "
    "LEFT JOIN medical_institution_contact c ON c.contact_no = u.contact_no "
)
_SORTS = {
    "user_type": "u.user_type",
    "login_id": "u.login_id",
    "user_status": "u.user_status",
    "last_login_at": "u.last_login_at",
    "display_name": "coalesce(c.contact_name, e.employee_name)",
    "user_id": "u.user_id",
}  # キーは application の USER_SORT_KEYS
# 利用者の行を先に取るときのロック。主キーを参照する行(操作記録・セッション)の追加は待たせない
# (管理の操作どうしで、相手の行を参照して行き詰まらないようにする)
_ROW_LOCK = " FOR NO KEY UPDATE"


class SqlUserRepository:
    def __init__(self, session):
        self.session = session

    def _all(self, sql: str, params: dict | None = None) -> list[dict]:
        return [dict(row) for row in self.session.execute(text(sql), params or {}).mappings()]

    def _one(self, sql: str, params: dict) -> dict | None:
        rows = self._all(sql, params)
        return rows[0] if rows else None

    def _exists(self, sql: str, params: dict) -> bool:
        return self.session.execute(text(f"SELECT EXISTS ({sql})"), params).scalar()

    # ---------------------------------------------------------------- 利用者
    def get(self, user_id: str, *, for_update: bool = False) -> User | None:
        lock = _ROW_LOCK if for_update else ""
        row = self._one(f"SELECT {_USER_COLUMNS} FROM app_user WHERE user_id = :id{lock}", {"id": user_id})
        return User(**row) if row else None

    def find_by_login(self, login_id: str, *, for_update: bool = False) -> User | None:
        lock = _ROW_LOCK if for_update else ""
        row = self._one(f"SELECT {_USER_COLUMNS} FROM app_user WHERE login_id = :login{lock}", {"login": login_id})
        return User(**row) if row else None

    def insert_user(self, values: dict, actor: Actor) -> None:
        insert_row(self.session, "app_user", values, actor, ("user_id",))

    def update_user(self, user_id: str, values: dict, expected_version: int, actor: Actor) -> int:
        return update_row(
            self.session, "app_user", {"user_id": user_id}, values, actor, expected_version=expected_version
        )

    def set_last_login(self, user_id: str, at: dt.datetime, actor: Actor) -> None:
        # 版は変えない(管理の画面の変更と衝突させない)
        update_row(self.session, "app_user", {"user_id": user_id}, {"last_login_at": at}, actor, bump=False)

    def profile(self, user: User) -> dict:
        if user.contact_no:
            row = self._one(
                "SELECT c.institution_code, i.institution_name, c.contact_name, c.department_name, c.email, "
                "c.invoice_recipient, c.contact_status FROM medical_institution_contact c "
                "JOIN medical_institution i ON i.institution_code = c.institution_code WHERE c.contact_no = :no",
                {"no": user.contact_no},
            )
        else:
            row = self.employee(user.employee_no) if user.employee_no else None
        return row or {}

    def count(self, criteria: UserCriteria) -> int:
        where, params = self._conditions(criteria)
        return self.session.execute(text("SELECT count(*)" + _SEARCH_FROM + where), params).scalar()

    def search(self, criteria: UserCriteria, *, limit: int, offset: int) -> list[dict]:
        where, params = self._conditions(criteria)
        order = order_by(criteria.sort, _SORTS)
        return self._all(
            "SELECT u.user_id, u.user_type, u.login_id, u.user_status, u.last_login_at, "
            "coalesce(c.contact_name, e.employee_name) AS display_name, "
            "ARRAY(SELECT r.role_code::text FROM user_role r WHERE r.user_id = u.user_id ORDER BY r.role_code) "
            "AS roles" + _SEARCH_FROM + where + f" ORDER BY {order}, u.user_id LIMIT :limit OFFSET :offset",
            {**params, "limit": limit, "offset": offset},
        )

    @staticmethod
    def _conditions(criteria: UserCriteria) -> tuple[str, dict]:
        parts, params = ["u.user_type <> 'バッチ'"], {}
        simple = (
            ("user_type", "u.user_type = :user_type"),
            ("user_status", "u.user_status = :user_status"),
            ("institution_code", "c.institution_code = :institution_code"),
            ("office_code", "e.office_code = :office_code"),
            (
                "role_code",
                "EXISTS (SELECT 1 FROM user_role x WHERE x.user_id = u.user_id AND x.role_code = :role_code)",
            ),
            ("last_login_at_from", "u.last_login_at >= :last_login_at_from"),
            ("last_login_at_to", "u.last_login_at <= :last_login_at_to"),
        )
        for name, condition in simple:
            value = getattr(criteria, name)
            if value:
                parts.append(condition)
                params[name] = value
        if criteria.keyword:
            parts.append(
                "(u.login_id ILIKE :keyword OR e.employee_name ILIKE :keyword OR c.contact_name ILIKE :keyword)"
            )
            params["keyword"] = like_contains(criteria.keyword)
        return " WHERE " + " AND ".join(parts), params

    # ---------------------------------------------------------------- 役割
    def roles(self) -> list[Role]:
        return [
            Role(**row)
            for row in self._all(
                "SELECT role_code, role_name, user_type, role_description FROM role ORDER BY role_code"
            )
        ]

    def role_codes(self, user_id: str) -> list[str]:
        return [
            row["role_code"]
            for row in self._all(
                "SELECT role_code FROM user_role WHERE user_id = :id ORDER BY role_code", {"id": user_id}
            )
        ]

    def role_rows(self, user_id: str) -> list[dict]:
        return self._all(
            "SELECT u.role_code, r.role_name, u.granted_on FROM user_role u JOIN role r ON r.role_code = "
            "u.role_code WHERE u.user_id = :id ORDER BY u.role_code",
            {"id": user_id},
        )

    def replace_roles(self, user_id: str, role_codes: list[str], granted_on: dt.date, actor: Actor) -> None:
        current = set(self.role_codes(user_id))
        for code in sorted(current - set(role_codes)):
            delete_row(self.session, "user_role", {"user_id": user_id, "role_code": code})
        for code in role_codes:
            if code not in current:
                insert_row(
                    self.session,
                    "user_role",
                    {"user_id": user_id, "role_code": code, "granted_on": granted_on},
                    actor,
                    ("user_id", "role_code"),
                )

    # ---------------------------------------------------------------- 社員・医療機関担当者・マスタ
    def employee(self, employee_no: str) -> dict | None:
        return self._one(
            "SELECT employee_name, office_code, email, employment_status, retired_on FROM employee "
            "WHERE employee_no = :no",
            {"no": employee_no},
        )

    def employee_has_user(self, employee_no: str) -> bool:
        return self._exists("SELECT 1 FROM app_user WHERE employee_no = :no", {"no": employee_no})

    def insert_employee(self, values: dict, actor: Actor) -> None:
        insert_row(self.session, "employee", values, actor, ("employee_no",))

    def update_employee(self, employee_no: str, values: dict, actor: Actor) -> None:
        update_row(self.session, "employee", {"employee_no": employee_no}, values, actor)

    def next_contact_no(self) -> str:
        number = self.session.execute(text("SELECT nextval('medical_institution_contact_contact_no_seq')")).scalar()
        return f"P{number:011d}"

    def insert_contact(self, values: dict, actor: Actor) -> None:
        insert_row(self.session, "medical_institution_contact", values, actor, ("contact_no",))

    def update_contact(self, contact_no: str, values: dict, actor: Actor) -> None:
        update_row(self.session, "medical_institution_contact", {"contact_no": contact_no}, values, actor)

    def office_exists(self, office_code: str) -> bool:
        return self._exists("SELECT 1 FROM sales_office WHERE office_code = :c", {"c": office_code})

    def institution_exists(self, institution_code: str) -> bool:
        return self._exists("SELECT 1 FROM medical_institution WHERE institution_code = :c", {"c": institution_code})

    def scope_sources(self, user: User) -> tuple[list[str], list[str], list[str]]:
        """(自分の医療機関, 担当の医療機関, 自分の営業所の医療機関)。"""

        def codes(sql, params):
            return [row["institution_code"] for row in self._all(sql, params)]

        own = (
            codes(
                "SELECT institution_code FROM medical_institution_contact WHERE contact_no = :no",
                {"no": user.contact_no},
            )
            if user.contact_no
            else []
        )
        if not user.employee_no:
            return own, [], []
        assigned = codes(
            "SELECT institution_code FROM medical_institution WHERE sales_rep_no = :no", {"no": user.employee_no}
        )
        office = codes(
            "SELECT i.institution_code FROM medical_institution i JOIN employee e "
            "ON e.office_code = i.office_code WHERE e.employee_no = :no",
            {"no": user.employee_no},
        )
        return own, assigned, office


class SqlSessionStore:
    """セッションの ID はハッシュだけを持つ。"""

    def __init__(self, session):
        self.session = session

    def _run(self, sql: str, params: dict):
        return self.session.execute(text(sql), params)

    def create(self, session_hash, user_id, now, expires_at, password_change_required, actor: Actor) -> None:
        insert_row(
            self.session,
            "session",
            {
                "session_hash": session_hash,
                "user_id": user_id,
                "started_at": now,
                "last_accessed_at": now,
                "expires_at": expires_at,
                "password_change_required": password_change_required,
            },
            actor,
            ("session_hash",),
        )

    def get(self, session_hash: str) -> dict | None:
        row = (
            self._run(
                "SELECT user_id, expires_at, password_change_required FROM session WHERE session_hash = :h",
                {"h": session_hash},
            )
            .mappings()
            .first()
        )
        return dict(row) if row else None

    def touch(self, session_hash, now, expires_at) -> None:
        self._run(
            "UPDATE session SET last_accessed_at = :now, expires_at = :exp, updated_at = now(), "
            "updated_by = user_id WHERE session_hash = :h",
            {"h": session_hash, "now": now, "exp": expires_at},
        )

    def delete(self, session_hash: str) -> None:
        self._run("DELETE FROM session WHERE session_hash = :h", {"h": session_hash})

    def delete_for_user(self, user_id: str, *, keep: str | None = None) -> None:
        self._run(
            "DELETE FROM session WHERE user_id = :u AND session_hash <> :keep", {"u": user_id, "keep": keep or ""}
        )

    def clear_password_change(self, session_hash: str, actor: Actor) -> None:
        update_row(
            self.session,
            "session",
            {"session_hash": session_hash},
            {"password_change_required": False},
            actor,
            bump=False,
        )
