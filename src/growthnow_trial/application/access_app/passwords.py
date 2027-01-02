"""パスワード再設定・変更・仮のパスワード(FN-050。API-102〜105)と、ロックの解除(FN-051。API-106)。"""

from __future__ import annotations

import time

from ...domain import audit
from ...domain.access import PasswordPolicy
from ..audit_app import RecordOperation
from ..common import Actor, BusinessError, Clock, LockTimeout
from .common import log, run_with_provider
from .ports import AccessUnitOfWorkFactory, IdentityProvider
from .users import require_version, target_user

# 再設定の申込は、登録の有無で応答の時間が変わらないように下限をそろえる(DC-178)
RESET_REQUEST_FLOOR_SECONDS = 0.25


def _record(uow, clock, user_id, function_id, client_address, detail, login_id_input=None, result=audit.SUCCESS):
    RecordOperation(uow.operation_logs, clock).record(
        user_id=user_id,
        login_id_input=login_id_input,
        operation_type=audit.UPDATE,
        function_id=function_id,
        target_table="app_user",
        target_key=user_id,
        result=result,
        operation_detail=detail,
        client_address=client_address,
    )


def _check_policy(new_password: str, login_id: str, is_current: bool) -> None:
    reasons = PasswordPolicy.violations(new_password, login_id)
    if is_current:
        reasons.append("今と同じパスワードは使えません")
    if reasons:
        raise BusinessError(
            "PASSWORD_POLICY_VIOLATION", field_errors=[{"field": "new_password", "message": r} for r in reasons]
        )


class RequestPasswordReset:
    def __init__(self, uow_factory: AccessUnitOfWorkFactory, provider: IdentityProvider, clock: Clock):
        self.uow_factory = uow_factory
        self.provider = provider
        self.clock = clock

    def run(self, login_id: str, client_address: str | None) -> None:
        started = time.monotonic()
        try:
            self._accept(login_id, client_address, send=True)
        except LockTimeout:
            # 利用者の行を待ち切れない。案内は送らず申込だけを残して、同じ応答を返す(登録の有無を分からせない)
            log.error("再設定の申込で利用者の行を待ち切れず、案内を送らなかった")
            self._accept(login_id, client_address, send=False)
        remaining = RESET_REQUEST_FLOOR_SECONDS - (time.monotonic() - started)
        if remaining > 0:
            time.sleep(remaining)

    def _accept(self, login_id: str, client_address: str | None, *, send: bool) -> None:
        """申込を記録して案内を頼む。送るときは、利用者の行を取ってから宛先を読み、依頼が済むまで持つ。

        メールアドレスの変更と停止は同じ行を取るので、読んだ宛先が依頼の前に古くならない(DC-191)。
        ロックの順は DB の行 → 認証の仕組みの状態。
        """
        with self.uow_factory() as uow:
            user = uow.users.find_by_login(login_id, for_update=send)
            if user is not None and user.is_batch:
                user = None
            _record(
                uow,
                self.clock,
                user.user_id if user else None,
                "FN-050",
                client_address,
                "パスワード再設定の申込",
                None if user else login_id,
            )
            email = uow.users.profile(user).get("email") if send and user and not user.is_suspended else None
            try:
                if email:
                    self.provider.request_password_reset(login_id, email=email, user_type=user.user_type)
                else:
                    self.provider.note_reset_request(login_id)
            except Exception as exc:  # noqa: BLE001  失敗しても同じ応答を返す(DC-188)
                log.error("再設定の案内の依頼が失敗した（%s）", type(exc).__name__)


class SetNewPassword:
    def __init__(self, uow_factory: AccessUnitOfWorkFactory, provider: IdentityProvider, clock: Clock):
        self.uow_factory = uow_factory
        self.provider = provider
        self.clock = clock

    def run(self, token: str, new_password: str, client_address: str | None) -> None:
        def work(uow, ask):
            login_id = self.provider.find_reset_token(token)
            found = uow.users.find_by_login(login_id) if login_id else None
            if found is None or found.is_batch:
                raise BusinessError("RESET_TOKEN_INVALID")
            user = uow.users.get(found.user_id, for_update=True)
            if user.is_suspended:
                raise BusinessError("RESET_TOKEN_INVALID")
            _check_policy(new_password, user.login_id, self.provider.is_current_password(user.login_id, new_password))
            uow.users.update_user(user.user_id, {}, user.version, Actor(user.user_id, "FN-050"))
            _record(uow, self.clock, user.user_id, "FN-050", client_address, "パスワードの再設定")
            uow.sessions.delete_for_user(user.user_id)
            ask(self.provider.set_new_password, token, new_password)

        run_with_provider(self.uow_factory, work)


class ChangePassword:
    def __init__(self, uow_factory: AccessUnitOfWorkFactory, provider: IdentityProvider, clock: Clock):
        self.uow_factory = uow_factory
        self.provider = provider
        self.clock = clock

    def run(self, user_id: str, session_id_hash: str, current: str, new: str, client_address: str | None) -> None:
        with self.uow_factory() as uow:
            user = uow.users.get(user_id)
        if not self.provider.status(user.login_id)["password_managed"]:
            raise BusinessError("FORBIDDEN")
        try:
            self.provider.verify_current_password(user.login_id, current)
        except BusinessError as error:
            if error.code == "ACCOUNT_LOCKED":
                self._end_locked_sessions(user_id, client_address)
            raise
        _check_policy(new, user.login_id, new == current)

        def work(uow, ask):
            locked = uow.users.get(user_id, for_update=True)
            uow.users.update_user(user_id, {}, locked.version, Actor(user_id, "FN-050"))
            _record(uow, self.clock, user_id, "FN-050", client_address, "パスワードの変更")
            uow.sessions.delete_for_user(user_id, keep=session_id_hash)
            uow.sessions.clear_password_change(session_id_hash, Actor(user_id, "FN-050"))
            ask(self.provider.change_password, user.login_id, current, new)

        run_with_provider(self.uow_factory, work)

    def _end_locked_sessions(self, user_id: str, client_address: str | None) -> None:
        """誤りが続いてロックになった。操作記録を残して、本人のセッションを全部消す。"""
        with self.uow_factory() as uow:
            uow.users.get(user_id, for_update=True)
            _record(uow, self.clock, user_id, "FN-050", client_address, "パスワードの変更", result=audit.DENIED)
            uow.sessions.delete_for_user(user_id)


class IssueTemporaryPassword:
    def __init__(self, uow_factory: AccessUnitOfWorkFactory, provider: IdentityProvider, clock: Clock):
        self.uow_factory = uow_factory
        self.provider = provider
        self.clock = clock

    def run(self, user_id: str, version: int, *, actor_id: str, client_address: str | None) -> dict:
        def work(uow, ask):
            user = target_user(uow, user_id)
            if user.is_suspended:
                raise BusinessError("NOT_FOUND")
            if not self.provider.status(user.login_id)["password_managed"]:
                raise BusinessError("FORBIDDEN")
            require_version(user, version)
            email = uow.users.profile(user).get("email")
            if not email:
                raise BusinessError("MAIL_NOT_REGISTERED")
            new_version = uow.users.update_user(user_id, {}, user.version, Actor(actor_id, "FN-050"))
            _record_admin(uow, self.clock, actor_id, user_id, "FN-050", client_address, "仮のパスワードの発行")
            uow.sessions.delete_for_user(user_id)
            ask(self.provider.issue_temporary_password, user.login_id, email=email, user_type=user.user_type)
            return {"user_id": user_id, "version": new_version}

        return run_with_provider(self.uow_factory, work)


class UnlockAccount:
    def __init__(self, uow_factory: AccessUnitOfWorkFactory, provider: IdentityProvider, clock: Clock):
        self.uow_factory = uow_factory
        self.provider = provider
        self.clock = clock

    def run(self, user_id: str, version: int, *, actor_id: str, client_address: str | None) -> dict:
        def work(uow, ask):
            user = target_user(uow, user_id)
            require_version(user, version)
            new_version = uow.users.update_user(user_id, {}, user.version, Actor(actor_id, "FN-051"))
            _record_admin(uow, self.clock, actor_id, user_id, "FN-051", client_address, "ロックの解除")
            ask(self.provider.unlock, user.login_id)
            return {"user_id": user_id, "version": new_version, "locked": False}

        return run_with_provider(self.uow_factory, work)


def _record_admin(uow, clock, actor_id, target_id, function_id, client_address, detail):
    RecordOperation(uow.operation_logs, clock).record(
        user_id=actor_id,
        operation_type=audit.UPDATE,
        function_id=function_id,
        target_table="app_user",
        target_key=target_id,
        operation_detail=detail,
        client_address=client_address,
    )
