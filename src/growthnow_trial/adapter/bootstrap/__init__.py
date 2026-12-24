"""起動の設定と組み立て(MD-30 の AdapterSettings・LocalOnlyGuard・AdapterAssembler)。"""
from __future__ import annotations

import logging
import weakref
from collections.abc import Mapping
from dataclasses import dataclass, field

import psycopg

from ...application.access_app import (AuthorizeRequest, ChangePassword, GetHelp, GetMe, HelpContact,
                                       IssueTemporaryPassword, Login, Logout, ManageUsersAndRoles,
                                       RequestPasswordReset, SetNewPassword, UnlockAccount)
from ...application.audit_app import SearchOperationLogs
from ...application.common import system_clock
from ...domain.access.role import CONTACT, EMPLOYEE
from ..auth import LocalIdentityProvider, SessionCookie
from ..errors import StartupError
from ..persistence import SqlAlchemyUnitOfWork, make_engine
from ..web_api.factory import UseCases, build_app

log = logging.getLogger("growthnow_trial.bootstrap")

# 設定の名前: (手元の代わりの値, 本番の値)
_MODES = {"AUTH_MODE": ("stub", "cognito"), "FILE_STORE_MODE": ("stub", "s3"), "MAIL_MODE": ("stub", "ses"),
          "EXTERNAL_IF_MODE": ("stub", "sftp")}


def _fail(message: str):
    log.error("起動できない: %s", message)
    raise StartupError(message)


@dataclass(frozen=True)
class HelpDeskSettings:
    phone_no: str = ""
    email: str = ""


@dataclass(frozen=True)
class DbSettings:
    host: str | None
    port: str | None
    database: str | None
    user: str | None
    password: str | None = field(repr=False)
    purge_user: str | None = None
    purge_password: str | None = field(default=None, repr=False)


@dataclass(frozen=True)
class AdapterSettings:
    app_env: str
    modes: dict[str, str]
    public_urls: dict[str, str]
    local_file_dir: str | None
    local_mail_dir: str | None
    local_users_file: str | None
    help_desk: HelpDeskSettings
    db: DbSettings

    @property
    def local(self) -> bool:
        return self.app_env == "local"

    @property
    def auth_mode(self) -> str:
        return self.modes["AUTH_MODE"]

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "AdapterSettings":
        app_env = env.get("APP_ENV") or ""
        modes = {}
        for name, (stub, real) in _MODES.items():
            value = env.get(name) or real  # 指定が無ければ本番の側(代わりを黙って選ばない)
            if value not in (stub, real):
                _fail(f"{name} の値が違う（{stub} か {real}）")
            modes[name] = value
        # LocalOnlyGuard: 手元の代わりは APP_ENV=local のときだけ
        stubs = [name for name, value in modes.items() if value == "stub"]
        if stubs and app_env != "local":
            _fail(f"APP_ENV が local でないのに手元の代わりが指定されている: {', '.join(stubs)}")

        def required(name: str) -> str:
            return env.get(name) or _fail(f"{name} が指定されていない")

        public_urls = {EMPLOYEE: required("PUBLIC_URL_INTERNAL").rstrip("/"),
                       CONTACT: required("PUBLIC_URL_PORTAL").rstrip("/")}
        file_dir = mail_dir = users_file = None
        if modes["AUTH_MODE"] == "stub":
            file_dir, mail_dir = required("LOCAL_FILE_DIR"), required("LOCAL_MAIL_DIR")
            users_file = required("LOCAL_USERS_FILE")
        return cls(
            app_env=app_env, modes=modes, public_urls=public_urls, local_file_dir=file_dir,
            local_mail_dir=mail_dir, local_users_file=users_file,
            help_desk=HelpDeskSettings(env.get("HELP_DESK_PHONE", ""), env.get("HELP_DESK_EMAIL", "")),
            db=DbSettings(env.get("PGHOST"), env.get("PGPORT"), env.get("PGDATABASE"), env.get("PGUSER"),
                          env.get("PGPASSWORD"), env.get("PGUSER_PURGE"), env.get("PGPASSWORD_PURGE")))

    def engine(self, *, purge: bool = False):
        """purge は操作記録の削除だけができる DB の利用者の接続(DC-191)。"""
        db = self.db
        return make_engine(host=db.host, port=db.port, database=db.database,
                           user=db.purge_user if purge else db.user,
                           password=db.purge_password if purge else db.password)

    def db_ok(self) -> bool:
        db = self.db
        params = {"host": db.host, "port": db.port, "dbname": db.database, "user": db.user,
                  "password": db.password}
        try:
            with psycopg.connect(connect_timeout=3, **{k: v for k, v in params.items() if v}) as conn:
                return conn.execute("select 1").fetchone() == (1,)
        except psycopg.Error:
            return False


class AdapterAssembler:
    """設定に合わせてポートに実装を渡し、FastAPI を組み立てる。"""

    def __init__(self, settings: AdapterSettings, *, clock=None, identity_provider=None):
        self.settings = settings
        self.clock = clock or system_clock
        self.identity_provider = identity_provider

    def _identity_provider(self):
        settings = self.settings
        if self.identity_provider is not None:
            return self.identity_provider
        if settings.auth_mode != "stub":
            _fail("AUTH_MODE=cognito の認証の実装がまだ無い（本番の環境を作る段で作る。DC-190）")
        provider = LocalIdentityProvider(
            users_file=settings.local_users_file, file_dir=settings.local_file_dir,
            mail_dir=settings.local_mail_dir, public_urls=settings.public_urls, clock=self.clock)
        provider.load_users()
        return provider

    def assemble(self):
        settings, clock = self.settings, self.clock
        for name in ("FILE_STORE_MODE", "MAIL_MODE", "EXTERNAL_IF_MODE"):
            # 本番の認証を渡した組み立て(試験)の外では、本番の実装が無いので起動しない
            if settings.modes[name] != "stub" and self.identity_provider is None:
                _fail(f"{name}={settings.modes[name]} の実装がまだ無い")
        provider = self._identity_provider()
        engine = settings.engine()

        def uow_factory():
            return SqlAlchemyUnitOfWork(engine)

        help_desk = settings.help_desk
        authorize = AuthorizeRequest(uow_factory, clock)
        cases = UseCases(
            login=Login(uow_factory, provider, clock, SessionCookie.new_id),
            logout=Logout(uow_factory, clock),
            me=GetMe(uow_factory),
            help=GetHelp(uow_factory, HelpContact(help_desk.phone_no, help_desk.email)),
            users=ManageUsersAndRoles(uow_factory, provider, clock,
                                      employee_password_managed=settings.auth_mode == "stub"),
            logs=SearchOperationLogs(uow_factory, clock),
            request_reset=RequestPasswordReset(uow_factory, provider, clock),
            set_password=SetNewPassword(uow_factory, provider, clock),
            change_password=ChangePassword(uow_factory, provider, clock),
            temporary_password=IssueTemporaryPassword(uow_factory, provider, clock),
            unlock=UnlockAccount(uow_factory, provider, clock))
        app = build_app(cases, public_urls=settings.public_urls, local=settings.local,
                        local_login=settings.auth_mode == "stub", db_ok=settings.db_ok)
        app.state.authorize_request = authorize
        app.state.identity_provider = provider
        app.state.clock = clock
        weakref.finalize(app, engine.dispose)
        return app


__all__ = ["AdapterAssembler", "AdapterSettings", "DbSettings", "HelpDeskSettings", "StartupError"]
