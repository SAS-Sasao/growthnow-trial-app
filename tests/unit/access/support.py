"""sales/access の単体テストの共通の補助。

呼び口は `.claude/state/tmp/access-interface.md`（原本は設計）。src/ の import は関数の中で行う（実装より先に書くため）。

使い方（fixture は conftest.py）:
    def test_UT_000_例(env):
        it = env.add_user("it01", ["IT_ADMIN"])          # DB の社員・利用者・役割と local-users.csv の行
        api = env.login(it)                              # API-113 でログインした呼び出し口（Cookie と Origin 付き）
        r = api.get("/api/internal/users")
        assert_error(r, 403, "FORBIDDEN", "この操作をする権限がありません")
"""
from __future__ import annotations

import datetime as dt
import email
import email.header
import hashlib
import json
import os
import pathlib
import re
import types
import uuid

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
JST = dt.timezone(dt.timedelta(hours=9))
URL_INTERNAL = "http://127.0.0.1:15173"
URL_PORTAL = "http://127.0.0.1:15174"
DEFAULT_NOW = "2027-10-01T09:00:00+09:00"
CODE = "123456"  # local-users.csv の確認コード（手元の初めのパスワード。架空）
_NO_ORIGIN = object()

HOSPITAL_ROLES = {"HOSPITAL_ORDER", "HOSPITAL_CONSUMPTION", "HOSPITAL_INVOICE"}


def ts(value) -> dt.datetime:
    """"2027-10-01T09:00:00+09:00" か datetime を tz つきの datetime にする。"""
    return value if isinstance(value, dt.datetime) else dt.datetime.fromisoformat(value)


class Clock:
    """差し替える時計。clock() が今の時刻を返す。"""

    def __init__(self, now=DEFAULT_NOW):
        self.now = ts(now)

    def __call__(self) -> dt.datetime:
        return self.now

    def set(self, value) -> None:
        self.now = ts(value)

    def advance(self, **kwargs) -> None:
        self.now += dt.timedelta(**kwargs)


def role_rows() -> list[dict]:
    """役割 15 個（原本は specs/design/sales/entities/EN-005.yaml の codes）。"""
    import yaml

    spec = yaml.safe_load((ROOT / "specs/design/sales/entities/EN-005.yaml").read_text(encoding="utf-8"))
    return [{k: c[k] for k in ("role_code", "role_name", "user_type")} for c in spec["codes"]]


# ---------------------------------------------------------------- DB
class Db:
    """試験の DB。行は dict で返す。自動コミット。"""

    COMMON = {"created_by": "BATCH", "created_program": "TEST", "updated_by": "BATCH", "updated_program": "TEST"}

    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, params=None):
        self.conn.execute(sql, params)

    def all(self, sql, params=None) -> list[dict]:
        cur = self.conn.execute(sql, params)
        names = [d.name for d in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchall()]

    def one(self, sql, params=None) -> dict | None:
        rows = self.all(sql, params)
        assert len(rows) <= 1, rows
        return rows[0] if rows else None

    def scalar(self, sql, params=None):
        return self.conn.execute(sql, params).fetchone()[0]

    def count(self, table, where="true", params=None) -> int:
        return self.scalar(f"SELECT count(*) FROM {table} WHERE {where}", params)

    def insert(self, table, **cols):
        """共通カラム（作成者など）を足して 1 行入れる。"""
        row = {**self.COMMON, **cols}
        names = ", ".join(row)
        marks = ", ".join(["%s"] * len(row))
        self.conn.execute(f"INSERT INTO {table} ({names}) VALUES ({marks})", list(row.values()))

    # よく見る行
    def user(self, user_id) -> dict | None:
        return self.one("SELECT * FROM app_user WHERE user_id = %s", [user_id])

    def user_by_login(self, login_id) -> dict | None:
        return self.one("SELECT * FROM app_user WHERE login_id = %s", [login_id])

    def roles_of(self, user_id) -> list[str]:
        return [r["role_code"] for r in self.all(
            "SELECT role_code FROM user_role WHERE user_id = %s ORDER BY role_code", [user_id])]

    def sessions(self, user_id=None) -> list[dict]:
        if user_id is None:
            return self.all("SELECT * FROM session ORDER BY started_at")
        return self.all("SELECT * FROM session WHERE user_id = %s ORDER BY started_at", [user_id])

    def logs(self, operation_type=None, result=None) -> list[dict]:
        rows = self.all("SELECT * FROM operation_log ORDER BY log_no")
        return [r for r in rows
                if (operation_type is None or r["operation_type"] == operation_type)
                and (result is None or r["result"] == result)]

    def break_operation_log(self):
        """operation_log への INSERT を本当に失敗させる。ログインの後に呼ぶ（ログインも記録を書くため）。"""
        self.conn.execute(
            "CREATE OR REPLACE FUNCTION test_fail_operation_log() RETURNS trigger LANGUAGE plpgsql AS "
            "$$ BEGIN RAISE EXCEPTION 'test: operation_log insert is broken'; END $$")
        self.conn.execute(
            "CREATE TRIGGER test_fail_operation_log BEFORE INSERT ON operation_log "
            "FOR EACH ROW EXECUTE FUNCTION test_fail_operation_log()")

    def fail_commit_on(self, table):
        """table に行を足した取引のコミットを失敗させる（遅延する制約トリガー）。"""
        self.conn.execute(
            "CREATE OR REPLACE FUNCTION test_fail_commit() RETURNS trigger LANGUAGE plpgsql AS "
            "$$ BEGIN RAISE EXCEPTION 'test: commit is broken'; END $$")
        self.conn.execute(
            f"CREATE CONSTRAINT TRIGGER test_fail_commit AFTER INSERT ON {table} "
            "DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION test_fail_commit()")

    def reset(self):
        """全部の表を空にし、テストで置いたトリガーを外し、基本の行を入れ直す。"""
        self.conn.execute("DROP FUNCTION IF EXISTS test_fail_operation_log() CASCADE")
        self.conn.execute("DROP FUNCTION IF EXISTS test_fail_commit() CASCADE")
        tables = [r["tablename"] for r in self.all("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")]
        self.conn.execute("TRUNCATE " + ", ".join(f'"{t}"' for t in tables) + " RESTART IDENTITY CASCADE")
        for seq in self.all("SELECT sequencename FROM pg_sequences WHERE schemaname = 'public'"):
            self.conn.execute(f'ALTER SEQUENCE "{seq["sequencename"]}" RESTART')
        seed_base(self)


def seed_base(db: Db) -> None:
    """バッチ用の利用者・営業所 S01/S02・役割 15 個・請求先・医療機関 H000000001/2（どちらも S01）。"""
    db.insert("app_user", user_id="BATCH", user_type="バッチ", login_id="BATCH", mfa_required=False,
              user_status="利用中")
    for code, name in (("S01", "架空第一営業所"), ("S02", "架空第二営業所")):
        db.insert("sales_office", office_code=code, office_name=name, office_type="営業所")
    for r in role_rows():
        db.insert("role", **r)
    db.insert("billing_party", billing_code="B000000001", billing_name="架空請求先", billing_type="医療機関ごと",
              postal_code="000-0000", address="架空県架空市1")
    add_institution(db, "H000000001", "架空総合病院")
    add_institution(db, "H000000002", "架空クリニック")


def add_institution(db: Db, code, name="架空医院", office="S01", sales_rep_no=None) -> None:
    db.insert("medical_institution", institution_code=code, institution_name=name, institution_type="病院",
              billing_code="B000000001", office_code=office, sales_rep_no=sales_rep_no, closing_day_type="月末",
              invoice_mail_required=False, lot_on_invoice=False, consignment_enabled=True, web_order_enabled=True,
              edi_enabled=False, trade_status="取引中")


# ---------------------------------------------------------------- 利用者の管理の要求の本文
def register_employee(employee_no, login_id, roles=("SALES_ADMIN",), office="S01", name="架空 太郎", email="auto"):
    """API-088 の社員の登録。email=None はメールアドレス無し。"""
    employee = {"employee_name": name, "office_code": office}
    if email == "auto":
        email = f"{employee_no.lower()}@example.invalid"
    if email is not None:
        employee["email"] = email
    return {"user_type": "社員", "employee_no": employee_no, "login_id": login_id, "employee": employee,
            "role_codes": list(roles)}


def register_contact(login_id, roles=("HOSPITAL_ORDER",), institution="H000000001", name="架空 花子",
                     email="auto"):
    """API-088 の医療機関担当者の登録。email=None はメールアドレス無し。"""
    contact = {"institution_code": institution, "contact_name": name, "invoice_recipient": False}
    if email == "auto":
        email = login_id if "@" in login_id else f"{login_id}@example.test"
    if email is not None:
        contact["email"] = email
    return {"user_type": "医療機関担当者", "login_id": login_id, "contact": contact, "role_codes": list(roles)}


def user_path(user_id, action=""):
    return f"/api/internal/users/{user_id}" + (f"/{action}" if action else "")


# ---------------------------------------------------------------- 認証の仕組みの代わり
class Spy:
    """identity_provider の包み。呼び出しを calls に残し、fail(名前) した口は RuntimeError にする。"""

    def __init__(self, inner):
        self._inner = inner
        self.calls: list[tuple[str, tuple, dict]] = []
        self.failing: set[str] = set()

    def fail(self, *names):
        self.failing.update(names)

    def heal(self):
        self.failing.clear()

    def called(self, name) -> list[tuple[tuple, dict]]:
        return [(a, k) for n, a, k in self.calls if n == name]

    def __getattr__(self, name):
        attr = getattr(self._inner, name)
        if not callable(attr):
            return attr

        def wrapper(*args, **kwargs):
            self.calls.append((name, args, kwargs))
            if name in self.failing:
                raise RuntimeError(f"test: identity_provider.{name} failed")
            return attr(*args, **kwargs)

        return wrapper


class FakeCognito(Spy):
    """本番の認証の戻り（API-078・082）を起こす代わり。

    verify_callback(params) は、params["code"] に結び付けた (login_id, password) を手元の代わりの
    authenticate に渡し、その戻り（と例外）をそのまま返す。認証の結果の形は実装の authenticate に従う。
    code が結び付いていなければ、違うパスワードで authenticate して失敗の結果にする。
    """

    def __init__(self, inner):
        super().__init__(inner)
        self.results: dict[str, tuple[str, str]] = {}

    def verify_callback(self, params):
        self.calls.append(("verify_callback", (params,), {}))
        login_id, password = self.results.get(params["code"], ("nobody@example.invalid", "wrong-code"))
        return self._inner.authenticate(login_id, password)


# ---------------------------------------------------------------- 呼び出し口
class Caller:
    """TestClient の包み。更新の要求には、道に合う Origin を付ける（origin= で差し替え・None で付けない）。"""

    def __init__(self, client, side="社員"):
        self.client = client
        self.side = side

    def default_origin(self, path):
        if path.startswith("/api/internal"):
            return URL_INTERNAL
        if path.startswith("/api/portal"):
            return URL_PORTAL
        return URL_INTERNAL if self.side == "社員" else URL_PORTAL

    def request(self, method, path, origin=_NO_ORIGIN, headers=None, **kwargs):
        headers = dict(headers or {})
        if method != "GET":
            value = self.default_origin(path) if origin is _NO_ORIGIN else origin
            if value is not None:
                headers["Origin"] = value
            if method == "POST":
                headers.setdefault("Idempotency-Key", str(uuid.uuid4()))
        return self.client.request(method, path, headers=headers, follow_redirects=False, **kwargs)

    def get(self, path, **kwargs):
        return self.request("GET", path, **kwargs)

    def post(self, path, **kwargs):
        return self.request("POST", path, **kwargs)

    def put(self, path, **kwargs):
        return self.request("PUT", path, **kwargs)

    @property
    def cookies(self):
        return self.client.cookies


def body_text(response) -> str:
    try:
        return json.dumps(response.json(), ensure_ascii=False)
    except ValueError:
        return response.text


def assert_error(response, status, code, message=None):
    assert response.status_code == status, (response.status_code, body_text(response))
    assert response.json().get("code") == code, body_text(response)
    if message is not None:
        assert message in body_text(response), body_text(response)


def assert_ok(response, status=200):
    assert response.status_code == status, (response.status_code, body_text(response))
    return response.json() if response.content else None


# ---------------------------------------------------------------- 環境
class Env:
    """1 件のテストの環境。組み立ては最初に app を使うときに行う。"""

    def __init__(self, db: Db, tmp_path: pathlib.Path):
        self.db = db
        self.clock = Clock()
        self.dir = tmp_path
        self.file_dir = tmp_path / "files"
        self.mail_dir = tmp_path / "mail"
        self.exchange_dir = tmp_path / "exchange"
        self.users_file = tmp_path / "local-users.csv"
        for d in (self.file_dir, self.mail_dir, self.exchange_dir):
            d.mkdir()
        self.codes: dict[str, str] = {}
        self._write_users_file()
        self.auth_mode = "stub"
        self.spy = None          # 組み立てた後の identity_provider の包み（Spy か FakeCognito）
        self._app = None
        self._seq = 0

    # ---- 行を足す
    def _next(self):
        self._seq += 1
        return self._seq

    def _write_users_file(self):
        lines = ["login_id,code"] + [f"{k},{v}" for k, v in self.codes.items()]
        self.users_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def add_to_users_file(self, login_id, code=CODE):
        self.codes[login_id] = code
        self._write_users_file()
        self._app = None

    def add_employee(self, employee_no=None, name="架空 太郎", office="S01", email="auto",
                     status="在籍", retired_on=None) -> str:
        n = self._next()
        employee_no = employee_no or f"E9{n:08d}"
        if email == "auto":
            email = f"emp{n}@example.invalid"
        self.db.insert("employee", employee_no=employee_no, employee_name=name, office_code=office, email=email,
                       employment_status=status, retired_on=retired_on)
        return employee_no

    def add_contact(self, contact_no=None, institution="H000000001", name="架空 花子", email="auto",
                    status="担当中", department=None, invoice_recipient=False) -> str:
        n = self._next()
        contact_no = contact_no or f"P9{n:010d}"
        if email == "auto":
            email = f"contact{n}@example.test"
        self.db.insert("medical_institution_contact", contact_no=contact_no, institution_code=institution,
                       contact_name=name, department_name=department, email=email,
                       invoice_recipient=invoice_recipient, contact_status=status)
        return contact_no

    def add_user(self, login_id, roles=(), *, user_id=None, hospital=None, status="利用中", suspended_on=None,
                 version=1, code=CODE, in_users_file=True, office="S01", institution="H000000001",
                 employee_no=None, contact_no=None, email="auto", name="架空 太郎", last_login_at=None,
                 employment_status="在籍", retired_on=None, contact_status="担当中", invoice_recipient=False):
        """社員か医療機関担当者と利用者と役割を足す。hospital を省くと役割から決める。

        返す物: user_id・login_id・user_type・code・employee_no・contact_no・email
        """
        roles = list(roles)
        if hospital is None:
            hospital = bool(HOSPITAL_ROLES & set(roles))
        user_id = user_id or str(uuid.uuid4())
        if email == "auto":
            email = f"{login_id.split('@')[0]}@example.test" if hospital else f"{login_id.split('@')[0]}@example.invalid"
        if hospital:
            employee_no = None
            contact_no = self.add_contact(contact_no, institution, name, email, contact_status,
                                          invoice_recipient=invoice_recipient)
        else:
            contact_no = None
            employee_no = self.add_employee(employee_no, name, office, email, employment_status, retired_on)
        user_type = "医療機関担当者" if hospital else "社員"
        self.db.insert("app_user", user_id=user_id, user_type=user_type, employee_no=employee_no,
                       contact_no=contact_no, login_id=login_id, idp_subject=f"sub-{login_id}",
                       mfa_required=hospital, user_status=status, suspended_on=suspended_on,
                       last_login_at=last_login_at, version=version)
        for r in roles:
            self.db.insert("user_role", user_id=user_id, role_code=r, granted_on=dt.date(2027, 4, 1))
        if in_users_file:
            self.add_to_users_file(login_id, code)
        return types.SimpleNamespace(user_id=user_id, login_id=login_id, user_type=user_type, code=code,
                                     employee_no=employee_no, contact_no=contact_no, email=email)

    # ---- 組み立て
    def environ(self) -> dict[str, str]:
        env = dict(os.environ)
        env.update({
            "APP_ENV": "local", "AUTH_MODE": self.auth_mode, "FILE_STORE_MODE": "stub", "MAIL_MODE": "stub",
            "EXTERNAL_IF_MODE": "stub",
            "PUBLIC_URL_INTERNAL": URL_INTERNAL, "PUBLIC_URL_PORTAL": URL_PORTAL,
            "PGUSER_OWNER": env.get("PGUSER", ""), "PGPASSWORD_OWNER": env.get("PGPASSWORD", ""),
            "PGUSER_PURGE": env.get("PGUSER", ""), "PGPASSWORD_PURGE": env.get("PGPASSWORD", ""),
            "LOCAL_FILE_DIR": str(self.file_dir), "LOCAL_EXCHANGE_DIR": str(self.exchange_dir),
            "LOCAL_MAIL_DIR": str(self.mail_dir), "LOCAL_USERS_FILE": str(self.users_file),
            "HELP_DESK_PHONE": "00-0000-0000", "HELP_DESK_EMAIL": "helpdesk@example.invalid",
        })
        return env

    def settings(self):
        from growthnow_trial.adapter.bootstrap import AdapterSettings

        return AdapterSettings.from_env(self.environ())

    def assemble(self, identity_provider=None):
        from growthnow_trial.adapter.bootstrap import AdapterAssembler

        return AdapterAssembler(self.settings(), clock=self.clock,
                                identity_provider=identity_provider).assemble()

    def local_provider(self):
        """手元の代わりの認証の仕組み（直接呼ぶ）。"""
        from growthnow_trial.adapter.auth import LocalIdentityProvider

        provider = LocalIdentityProvider(
            users_file=self.users_file, file_dir=self.file_dir, mail_dir=self.mail_dir,
            public_urls={"社員": URL_INTERNAL, "医療機関担当者": URL_PORTAL}, clock=self.clock)
        provider.load_users()
        return provider

    @property
    def app(self):
        if self._app is None:
            if self.auth_mode == "stub":
                inner = self.assemble().state.identity_provider
                wrapper = Spy(inner)
            else:
                wrapper = FakeCognito(self.local_provider())
            if self.spy is not None:
                wrapper.failing = self.spy.failing
                wrapper.calls = self.spy.calls
                if isinstance(wrapper, FakeCognito):
                    wrapper.results = self.spy.results
            self.spy = wrapper
            self._app = self.assemble(identity_provider=wrapper)
        return self._app

    def use_cognito(self):
        """本番の構成（AUTH_MODE=cognito）にする。認証の仕組みは FakeCognito。組み立てた包みを返す。"""
        self.auth_mode = "cognito"
        self._app = None
        self.spy = None
        self.app
        return self.spy

    def client(self, side="社員") -> Caller:
        """Cookie の無い呼び出し口。"""
        from fastapi.testclient import TestClient

        return Caller(TestClient(self.app, base_url="https://testserver", raise_server_exceptions=False), side)

    def local_login(self, caller: Caller, login_id, password):
        """API-113 を呼んで応答を返す。"""
        return caller.post("/api/auth/local/login", json={"login_id": login_id, "password": password})

    def login(self, user, password=None) -> Caller:
        """add_user の戻りでログインした呼び出し口（成功を確かめる）。"""
        caller = self.client(user.user_type)
        response = self.local_login(caller, user.login_id, password or user.code)
        assert response.status_code == 200, (response.status_code, body_text(response))
        return caller

    def callback(self, user, side=None, password=None, code="token-ok"):
        """本番の認証の戻り（API-078 社内・API-082 医療機関）。use_cognito() の後に呼ぶ。(呼び出し口, 応答)。"""
        side = side or user.user_type
        caller = self.client(side)
        self.spy.results[code] = (user.login_id, password or user.code)
        path = "/api/internal/auth/callback" if side == "社員" else "/api/portal/auth/callback"
        return caller, caller.get(path, params={"code": code, "state": "test-state"})

    # ---- 手元のメール
    def mails(self) -> list[str]:
        """LOCAL_MAIL_DIR の 1 通ごとの中身（符号化は解いて、生の文に足して返す）。古い順。"""
        files = sorted((p for p in self.mail_dir.rglob("*") if p.is_file()),
                       key=lambda p: (p.stat().st_mtime_ns, p.name))
        return [_read_mail(p) for p in files]


def _read_mail(path: pathlib.Path) -> str:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    message = email.message_from_bytes(raw)
    parts = []
    for key, value in message.items():
        parts.append(f"{key}: {email.header.make_header(email.header.decode_header(value))}")
    if message.keys():
        for part in message.walk():
            payload = part.get_payload(decode=True)
            if payload and part.get("Content-Transfer-Encoding"):
                parts.append(payload.decode(part.get_content_charset() or "utf-8", errors="replace"))
    return "\n".join([text, *parts])


def reset_token(mail_text: str) -> str:
    """再設定の案内のリンクの値（クエリの token）。"""
    found = re.search(r"[?&#]token=([A-Za-z0-9_\-]+)", mail_text)
    assert found, "メールに token= の付いたリンクが無い: " + mail_text
    return found.group(1)


def session_hash(session_id: str) -> str:
    return hashlib.sha256(session_id.encode()).hexdigest()


def require_pg():
    if not os.environ.get("PGHOST"):
        pytest.fail("試験の DB が無い。PGHOST・PGPORT・PGUSER・PGPASSWORD・PGDATABASE を付けて回す")
