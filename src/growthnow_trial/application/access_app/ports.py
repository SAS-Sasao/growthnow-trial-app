"""MD-21 のポート。実装は adapter(MD-24・MD-26)。"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from ...domain.access import Role, User
from ..audit_app import AuditUnitOfWork
from ..common import Actor

# 利用者の検索の並び順に使えるキー
USER_SORT_KEYS = ("user_type", "login_id", "user_status", "last_login_at", "display_name", "user_id")


@dataclass(frozen=True)
class AuthResult:
    """認証の仕組みが本人と認めた結果。"""

    login_id: str
    temporary: bool = False  # 仮のパスワード
    disabled: bool = False  # 認証の仕組みの側で止まっている


@dataclass(frozen=True)
class UserCriteria:
    user_type: str | None = None
    keyword: str | None = None
    role_code: str | None = None
    user_status: str | None = None
    institution_code: str | None = None
    office_code: str | None = None
    last_login_at_from: dt.datetime | None = None
    last_login_at_to: dt.datetime | None = None
    sort: tuple[tuple[str, bool], ...] = (("user_type", False), ("login_id", False))


class IdentityProvider(Protocol):
    """本人の確認とパスワードの扱い。パスワードと失敗の回数は業務の DB に持たない(DC-174)。

    本番の認証の戻り(API-078・082)の verify_callback(params) は、持つ実装だけが足す。
    """

    def authenticate(self, login_id: str, password: str) -> AuthResult: ...

    def create_account(self, login_id: str, email: str, password: str, *, user_type: str | None = None) -> None: ...

    def change_login_id(self, login_id: str, new_login_id: str) -> None: ...

    def change_email(self, login_id: str, email: str, *, old_email: str | None = None) -> None: ...

    def disable_account(self, login_id: str) -> None: ...

    def enable_account(self, login_id: str) -> None: ...

    def delete_account(self, login_id: str) -> None: ...

    def request_password_reset(self, login_id: str, *, email: str, user_type: str) -> None: ...

    def note_reset_request(self, login_id: str) -> None:
        """案内を送らない申込。送る申込と同じ回数だけ書き込む(登録の有無を時間で分からせない)。"""
        ...

    def find_reset_token(self, token: str) -> str | None: ...

    def is_current_password(self, login_id: str, password: str) -> bool: ...

    def set_new_password(self, token: str, new_password: str) -> None: ...

    def verify_current_password(self, login_id: str, password: str) -> None: ...

    def change_password(self, login_id: str, current: str, new: str) -> None: ...

    def issue_temporary_password(self, login_id: str, *, email: str, user_type: str) -> None: ...

    def unlock(self, login_id: str) -> None: ...

    def status(self, login_id: str) -> dict: ...


class UserRepository(Protocol):
    def get(self, user_id: str, *, for_update: bool = False) -> User | None: ...

    def find_by_login(self, login_id: str, *, for_update: bool = False) -> User | None: ...

    def insert_user(self, values: dict, actor: Actor) -> None: ...

    def update_user(self, user_id: str, values: dict, expected_version: int, actor: Actor) -> int: ...

    def set_last_login(self, user_id: str, at: dt.datetime, actor: Actor) -> None: ...

    def profile(self, user: User) -> dict: ...

    def count(self, criteria: UserCriteria) -> int: ...

    def search(self, criteria: UserCriteria, *, limit: int, offset: int) -> list[dict]: ...

    def roles(self) -> list[Role]: ...

    def role_codes(self, user_id: str) -> list[str]: ...

    def role_rows(self, user_id: str) -> list[dict]: ...

    def replace_roles(self, user_id: str, role_codes: list[str], granted_on: dt.date, actor: Actor) -> None: ...

    def employee(self, employee_no: str) -> dict | None: ...

    def employee_has_user(self, employee_no: str) -> bool: ...

    def insert_employee(self, values: dict, actor: Actor) -> None: ...

    def update_employee(self, employee_no: str, values: dict, actor: Actor) -> None: ...

    def next_contact_no(self) -> str: ...

    def insert_contact(self, values: dict, actor: Actor) -> None: ...

    def update_contact(self, contact_no: str, values: dict, actor: Actor) -> None: ...

    def office_exists(self, office_code: str) -> bool: ...

    def institution_exists(self, institution_code: str) -> bool: ...

    def scope_sources(self, user: User) -> tuple[list[str], list[str], list[str]]: ...


class SessionStore(Protocol):
    def create(
        self,
        session_hash: str,
        user_id: str,
        now: dt.datetime,
        expires_at: dt.datetime,
        password_change_required: bool,
        actor: Actor,
    ) -> None: ...

    def get(self, session_hash: str) -> dict | None: ...

    def touch(self, session_hash: str, now: dt.datetime, expires_at: dt.datetime) -> None: ...

    def delete(self, session_hash: str) -> None: ...

    def delete_for_user(self, user_id: str, *, keep: str | None = None) -> None: ...

    def clear_password_change(self, session_hash: str, actor: Actor) -> None: ...


class AccessUnitOfWork(AuditUnitOfWork, Protocol):
    users: UserRepository
    sessions: SessionStore

    def __enter__(self) -> "AccessUnitOfWork": ...


AccessUnitOfWorkFactory = Callable[[], AccessUnitOfWork]
