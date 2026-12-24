"""MD-21 のポート。実装は adapter(MD-24・MD-26)。"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Protocol

from ...domain.access import Role, User


@dataclass(frozen=True)
class AuthResult:
    """認証の仕組みが本人と認めた結果。"""

    login_id: str
    temporary: bool = False  # 仮のパスワード
    disabled: bool = False   # 認証の仕組みの側で止まっている


@dataclass(frozen=True)
class Actor:
    """行を書く利用者とプログラム(共通カラム)。"""

    user_id: str
    program: str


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
    """本人の確認とパスワードの扱い。パスワードと失敗の回数は業務の DB に持たない(DC-174)。"""

    def authenticate(self, login_id: str, password: str) -> AuthResult: ...

    def create_account(self, login_id: str, email: str, password: str, *, user_type: str | None = None) -> None: ...

    def change_login_id(self, login_id: str, new_login_id: str) -> None: ...

    def change_email(self, login_id: str, email: str, *, old_email: str | None = None) -> None: ...

    def disable_account(self, login_id: str) -> None: ...

    def enable_account(self, login_id: str) -> None: ...

    def delete_account(self, login_id: str) -> None: ...

    def request_password_reset(self, login_id: str, *, email: str, user_type: str) -> None: ...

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

    def find_by_login(self, login_id: str) -> User | None: ...

    def role_codes(self, user_id: str) -> list[str]: ...

    def roles(self) -> list[Role]: ...

    def profile(self, user: User) -> dict: ...


class SessionStore(Protocol):
    def create(self, session_hash: str, user_id: str, now: dt.datetime, expires_at: dt.datetime,
               password_change_required: bool, actor: Actor) -> None: ...

    def get(self, session_hash: str) -> dict | None: ...

    def touch(self, session_hash: str, now: dt.datetime, expires_at: dt.datetime) -> None: ...

    def delete(self, session_hash: str) -> None: ...

    def delete_for_user(self, user_id: str, *, keep: str | None = None) -> None: ...

    def clear_password_change(self, session_hash: str, actor: Actor) -> None: ...
