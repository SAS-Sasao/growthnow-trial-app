"""ログイン・ログアウト・権限の確認(FN-042)。"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from ...domain import audit
from ...domain.access import PERMISSION_BY_ID, DataScope, Permission, User
from ...domain.access.role import CONTACT, EMPLOYEE
from ..audit_app import RecordOperation
from ..common import Actor, BusinessError, Clock
from .common import session_hash
from .ports import AccessUnitOfWork, AccessUnitOfWorkFactory, AuthResult, IdentityProvider

IDLE_LIMIT = dt.timedelta(minutes=30)
# 仮のパスワードの間も使える API(パスワード変更・自分の情報・ログアウト・ヘルプ。DC-105・DC-178)
ALLOWED_WITH_TEMPORARY = frozenset({"API-104", "API-080", "API-084", "API-079", "API-083", "API-112"})
PATH_MENU = "/menu"
PATH_PASSWORD = "/password"


@dataclass(frozen=True)
class LoginResult:
    session_id: str
    user_type: str
    redirect_to: str


class Login:
    """認証の仕組みの結果からセッションを作る。

    利用者の行を先に取ってから本人を確かめる。パスワードの再設定などと順に並ぶので、古いパスワードで
    確かめたセッションが、セッションを消す処理の後に作られることはない。行を取る順は、どの処理も
    利用者の行 → セッションの行。
    previous は、同じブラウザに残っている Cookie のセッション ID(利用者区分ごと)。
    """

    def __init__(
        self,
        uow_factory: AccessUnitOfWorkFactory,
        provider: IdentityProvider,
        clock: Clock,
        new_session_id: Callable[[], str],
    ):
        self.uow_factory = uow_factory
        self.provider = provider
        self.clock = clock
        self.new_session_id = new_session_id

    def by_password(
        self, login_id: str, password: str, client_address: str | None, previous: Mapping[str, str | None] | None = None
    ) -> LoginResult:
        return self._login(
            lambda: self.provider.authenticate(login_id, password), login_id, client_address, previous or {}
        )

    def by_callback(
        self, params: dict, client_address: str | None, previous: Mapping[str, str | None] | None = None
    ) -> LoginResult:
        verify = getattr(self.provider, "verify_callback", None)
        if verify is None:
            raise BusinessError("LOGIN_FAILED")
        return self._login(lambda: verify(params), None, client_address, previous or {})

    def _login(
        self,
        authenticate: Callable[[], AuthResult],
        login_id: str | None,
        client_address: str | None,
        previous: Mapping[str, str | None],
    ) -> LoginResult:
        with self.uow_factory() as uow:
            user = uow.users.find_by_login(login_id, for_update=True) if login_id else None
            try:
                result = authenticate()
            except BusinessError as error:
                failure = error
                if login_id is None and error.login_id:
                    login_id = error.login_id
                    user = uow.users.find_by_login(login_id, for_update=True)
            else:
                if result.login_id != login_id:
                    login_id = result.login_id
                    user = uow.users.find_by_login(login_id, for_update=True)
                if user is None or user.is_batch:
                    failure = BusinessError("LOGIN_FAILED")
                elif user.is_suspended or result.disabled:
                    failure = BusinessError("ACCOUNT_SUSPENDED")
                else:
                    return self._open_session(uow, user, result, client_address, previous.get(user.user_type))
            self._record_failure(uow, user, login_id, client_address)
        raise failure

    def _open_session(
        self,
        uow: AccessUnitOfWork,
        user: User,
        result: AuthResult,
        client_address: str | None,
        previous_session_id: str | None,
    ) -> LoginResult:
        now = self.clock()
        session_id = self.new_session_id()
        actor = Actor(user.user_id, "FN-042")
        uow.users.set_last_login(user.user_id, now, actor)
        if previous_session_id:
            uow.sessions.delete(session_hash(previous_session_id))
        uow.sessions.create(session_hash(session_id), user.user_id, now, now + IDLE_LIMIT, result.temporary, actor)
        RecordOperation(uow.operation_logs, self.clock).record(
            user_id=user.user_id,
            operation_type=audit.LOGIN,
            function_id="FN-042",
            target_table="app_user",
            target_key=user.user_id,
            client_address=client_address,
        )
        return LoginResult(session_id, user.user_type, PATH_PASSWORD if result.temporary else PATH_MENU)

    def _record_failure(
        self, uow: AccessUnitOfWork, user: User | None, login_id: str | None, client_address: str | None
    ) -> None:
        """登録の無いログイン ID は利用者 ID を空にして、入力されたログイン ID を残す(DC-178)。

        ロックになっていたら、同じ取引で本人のセッションを全部消す。
        """
        RecordOperation(uow.operation_logs, self.clock).record(
            user_id=user.user_id if user else None,
            login_id_input=None if user else (login_id[:254] if login_id else None),
            operation_type=audit.LOGIN,
            function_id="FN-042",
            result=audit.DENIED,
            client_address=client_address,
        )
        if user and not user.is_batch and self.provider.status(user.login_id)["locked"]:
            uow.sessions.delete_for_user(user.user_id)


class Logout:
    """使っているセッションだけを消す(DC-188)。"""

    def __init__(self, uow_factory: AccessUnitOfWorkFactory, clock: Clock):
        self.uow_factory = uow_factory
        self.clock = clock

    def run(self, user_id: str, session_id_hash: str, reason: str | None, client_address: str | None) -> None:
        with self.uow_factory() as uow:
            RecordOperation(uow.operation_logs, self.clock).record(
                user_id=user_id,
                operation_type=audit.LOGOUT,
                function_id="FN-042",
                target_table="app_user",
                target_key=user_id,
                operation_detail=reason,
                client_address=client_address,
            )
            uow.sessions.delete(session_id_hash)


@dataclass(frozen=True)
class Principal:
    """ログインしている人。"""

    user: User
    session_hash: str
    expires_at: dt.datetime
    password_change_required: bool


@dataclass(frozen=True)
class Authorization:
    data_scope: DataScope
    role_codes: frozenset[str]


class AuthorizeRequest:
    """役割と見られる範囲を要求のたびに DB から読む(DC-186)。"""

    def __init__(self, uow_factory: AccessUnitOfWorkFactory, clock: Clock):
        self.uow_factory = uow_factory
        self.clock = clock

    def resolve_session(
        self, session_id: str | None, user_types: tuple[str, ...] = (EMPLOYEE, CONTACT), *, extend: bool = True
    ) -> Principal | None:
        """有効なセッションの持ち主。無い・切れた・口の違うときは None。期限切れの行は消す。"""
        if not session_id:
            return None
        hashed = session_hash(session_id)
        now = self.clock()
        with self.uow_factory() as uow:
            row = uow.sessions.get(hashed)
            if row is None:
                return None
            if now >= row["expires_at"]:
                uow.sessions.delete(hashed)
                return None
            user = uow.users.get(row["user_id"])
            if user is None or user.is_batch or user.is_suspended or user.user_type not in user_types:
                return None
            expires_at = row["expires_at"]
            if extend:
                expires_at = now + IDLE_LIMIT
                uow.sessions.touch(hashed, now, expires_at)
            return Principal(user, hashed, expires_at, row["password_change_required"])

    def check(self, user_id: str, api_id: str, *, password_change_required: bool = False) -> Authorization:
        """API を使えなければ BusinessError。使えれば見られる範囲を返す。"""
        permission = PERMISSION_BY_ID[api_id]
        if password_change_required and api_id not in ALLOWED_WITH_TEMPORARY:
            raise BusinessError("PASSWORD_CHANGE_REQUIRED")
        with self.uow_factory() as uow:
            user = uow.users.get(user_id)
            if user is None or user.is_batch or user.is_suspended:
                raise BusinessError("FORBIDDEN")
            roles = Permission(frozenset(uow.users.role_codes(user_id)))
            if not roles.allows(permission.roles):
                raise BusinessError("FORBIDDEN")
            if permission.all_institutions:
                scope = DataScope(None)
            else:
                own, assigned, office = uow.users.scope_sources(user)
                scope = DataScope.decide(
                    roles.usable_roles(permission.roles), own=own, assigned=assigned, office=office
                )
        return Authorization(scope, roles.role_codes)

    def record_denied(self, user_id: str, api_id: str, client_address: str | None) -> None:
        """権限が無くて止めた操作。業務の更新の無い短い取引で 1 件残す(DC-187)。"""
        permission = PERMISSION_BY_ID[api_id]
        kind = {"GET": audit.VIEW, "PUT": audit.UPDATE}.get(permission.method, audit.CREATE)
        if permission.path.endswith("cancel"):
            kind = audit.CANCEL
        with self.uow_factory() as uow:
            RecordOperation(uow.operation_logs, self.clock).record(
                user_id=user_id,
                operation_type=kind,
                function_id=permission.function_id,
                result=audit.DENIED,
                operation_detail=api_id,
                client_address=client_address,
            )
