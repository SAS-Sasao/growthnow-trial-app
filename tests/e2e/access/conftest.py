"""sales/access の画面を通す確かめの共有の補助。

起動済みの compose（社内 15173・医療機関 15174・API 18000）に向ける。つながらないときは飛ばさず落ちる。
利用者: 見本の利用者（seeds/local/・local-users.csv）は読むだけにし、状態を変える場面の利用者は
テストごとに API で登録する（仮のパスワードは手元のメールから読む）。何度回しても同じ結果になる。
DB の確認は `docker compose exec -T db psql`（コンテナの中の接続）。
"""
from __future__ import annotations

import csv
import email
import json
import os
import pathlib
import re
import subprocess
import sys
import types
import uuid

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import evidence  # noqa: E402

URLS = {
    "internal": os.environ.get("WEB_INTERNAL_URL", "http://127.0.0.1:15173").rstrip("/"),
    "portal": os.environ.get("WEB_PORTAL_URL", "http://127.0.0.1:15174").rstrip("/"),
}
MAIL_DIR = pathlib.Path(os.environ.get("E2E_MAIL_DIR", ROOT / "local-data/mail"))
expect.set_options(timeout=5000)

# 画面の道筋（設計の YAML に決まりが無いので、access-interface.md の表をここ 1 か所に置く）
ROUTES = {"SC-11": "/login", "SC-14": "/menu", "SC-15": "/menu", "SC-22": "/users", "SC-23": "/operation-logs",
          "SC-31": "/password-reset", "SC-32": "/password", "SC-33": "/error", "SC-34": "/help"}

PASSWORD = "kaede-hibari-31"      # 登録した利用者を使い始めるときに設定する値（架空）
NEW_PASSWORD = "kumo-yama-24"     # 結合テスト仕様の値
MESSAGES = {m["code"]: m["text"] for m in
            json.loads((ROOT / "src/web/shared/messages.json").read_text(encoding="utf-8")) if m.get("code")}


def route(screen):
    return ROUTES.get(screen, "/" + screen.lower())


def screen_message(screen, message_id):
    """画面の YAML の文言。"""
    import yaml

    spec = yaml.safe_load((ROOT / f"specs/design/sales/screens/{screen}.yaml").read_text(encoding="utf-8"))
    return {m["id"]: m["text"] for m in spec["messages"] if "id" in m}[message_id]


def sample_user(login_id):
    """見本の利用者（確認コードは local-users.csv）。"""
    path = ROOT / "local-data/users/local-users.csv"
    if not path.exists():
        path = ROOT / "docker/local-users.csv.example"
    with path.open(encoding="utf-8") as f:
        codes = {row["login_id"]: row["code"] for row in csv.DictReader(f)}
    return types.SimpleNamespace(login_id=login_id, password=codes[login_id])


def sample_admin():
    return sample_user("local-staff01@example.com")


def sample_clerk():
    return sample_user("local-staff02@example.com")


# ---------------------------------------------------------------- DB
def compose(*args, stdin=None):
    done = subprocess.run(["docker", "compose", *args], cwd=ROOT, input=stdin, capture_output=True, text=True,
                          check=False)
    assert done.returncode == 0, done.stderr
    return done.stdout


def q(value) -> str:
    return "NULL" if value is None else "'" + str(value).replace("'", "''") + "'"


def psql(sql) -> str:
    return compose("exec", "-T", "db", "sh", "-c", 'psql -U postgres -d "${POSTGRES_DB:-growthnow}" -v '
                   'ON_ERROR_STOP=1 -q -At', stdin=sql).strip()


def scalar(sql) -> int:
    return int(psql(sql))


def session_count(user_id) -> int:
    return scalar(f"SELECT count(*) FROM session WHERE user_id = {q(user_id)}")


def user_row(user_id):
    status, version = psql(f"SELECT user_status, version FROM app_user WHERE user_id = {q(user_id)}").split("|")
    return types.SimpleNamespace(status=status, version=int(version))


def log_count(where="true") -> int:
    return scalar(f"SELECT count(*) FROM operation_log WHERE {where}")


@pytest.fixture
def broken():
    """DB を本当に失敗させる。テストの終わりに必ず外す。"""
    names = []

    def make(table, commit=False):
        name = f"e2e_fail_{uuid.uuid4().hex[:8]}"
        head = (f"CREATE CONSTRAINT TRIGGER {name} AFTER INSERT ON {table} DEFERRABLE INITIALLY DEFERRED"
                if commit else f"CREATE TRIGGER {name} BEFORE INSERT ON {table}")
        psql(f"CREATE FUNCTION {name}() RETURNS trigger LANGUAGE plpgsql AS "
             f"$$ BEGIN RAISE EXCEPTION 'e2e: broken'; END $$;\n{head} FOR EACH ROW EXECUTE FUNCTION {name}();")
        names.append(name)

    def restore():
        while names:
            psql(f"DROP FUNCTION IF EXISTS {names.pop()}() CASCADE")

    make.restore = restore
    yield make
    restore()


# ---------------------------------------------------------------- メール
def _body(path) -> str:
    raw = path.read_bytes()
    message = email.message_from_bytes(raw)
    if not message.keys():
        return raw.decode("utf-8", errors="replace")
    parts = [p.get_payload(decode=True).decode(p.get_content_charset() or "utf-8", errors="replace")
             for p in message.walk() if not p.is_multipart() and p.get_payload(decode=True)]
    headers = [str(email.header.make_header(email.header.decode_header(v))) for v in message.values()]
    return "\n".join(headers) + "\n\n" + "\n".join(parts)


def mails_to(address) -> list[str]:
    """address を含むメール（古い順）。"""
    if not MAIL_DIR.exists():
        return []
    files = sorted((p for p in MAIL_DIR.rglob("*") if p.is_file()), key=lambda p: (p.stat().st_mtime_ns, p.name))
    return [t for t in (_body(p) for p in files) if address in t]


def mail_count() -> int:
    """手元のメールのフォルダの通数（宛先を問わない）。"""
    return len([p for p in MAIL_DIR.rglob("*") if p.is_file()]) if MAIL_DIR.exists() else 0


def mailed_password(address) -> str:
    """最後の案内の本文の「パスワード」の語の後の、12〜64 字の英数記号（URL とアドレスを除く）。"""
    found = mails_to(address)
    assert found, f"{address} 宛てのメールが無い"
    text = found[-1].split("\n\n", 1)[-1]
    for token in re.findall(r"[\x21-\x7e]+", text[text.find("パスワード"):]):
        if 12 <= len(token) <= 64 and "://" not in token and "@" not in token:
            return token
    raise AssertionError("案内の本文に仮のパスワードが読めない: " + text)


def reset_link(address) -> str:
    found = mails_to(address)
    assert found, f"{address} 宛てのメールが無い"
    links = re.findall(r"https?://[^\s\"<>]+token=[A-Za-z0-9_\-]+", found[-1])
    assert links, found[-1]
    return links[-1]


# ---------------------------------------------------------------- API（準備と、仕様が API を直接呼ぶ操作）
class Api:
    def __init__(self, context, side):
        self.context, self.base = context, URLS[side]

    def call(self, method, path, data=None, params=None):
        headers = {"Origin": self.base, "Idempotency-Key": str(uuid.uuid4())}
        return self.context.fetch(self.base + path, method=method, data=data, params=params, headers=headers,
                                  max_redirects=0)


@pytest.fixture(scope="session")
def playwright():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright):
    chromium = playwright.chromium.launch()
    started = evidence.now()
    evidence.run_info(chromium.version, started)
    yield chromium
    evidence.run_info(chromium.version, started, evidence.now())
    chromium.close()


@pytest.fixture
def new_api(playwright):
    contexts = []

    def make(side="internal", user=None):
        context = playwright.request.new_context()
        contexts.append(context)
        api = Api(context, side)
        if user is not None:
            response = api.call("POST", "/api/auth/local/login",
                                {"login_id": user.login_id, "password": user.password})
            assert response.status == 200, (response.status, response.text())
        return api

    yield make
    for context in contexts:
        context.dispose()


@pytest.fixture
def new_page(browser):
    contexts = []

    def make(**options):
        options = {"viewport": {"width": 1280, "height": 800}, "timezone_id": "Asia/Tokyo", "locale": "ja-JP",
                   "color_scheme": "light", "accept_downloads": True, **options}
        context = browser.new_context(**options)
        contexts.append(context)
        context.set_default_timeout(5000)
        context.set_default_navigation_timeout(20000)
        return context.new_page()

    yield make
    for context in contexts:
        context.close()


@pytest.fixture
def page(new_page):
    return new_page()


@pytest.fixture
def make_user(new_api):
    """利用者を API で登録する。ready なら仮のパスワードを PASSWORD に変えて使える状態にする。"""

    def make(roles, *, ready=True, name="架空 結合", plain_login_id=False):
        """plain_login_id はログイン ID をメールアドレスでない文字列（tantou-…）にする。"""
        hospital = any(r.startswith("HOSPITAL_") for r in roles)
        mark = uuid.uuid4().hex[:8]
        address = f"e2e-{mark}@{'example.test' if hospital else 'example.invalid'}"
        login_id = f"tantou-{mark}" if plain_login_id else address
        body = {"login_id": login_id, "role_codes": list(roles),
                "user_type": "医療機関担当者" if hospital else "社員"}
        if hospital:
            body["contact"] = {"institution_code": "LOCAL001", "contact_name": name, "email": address,
                               "invoice_recipient": False}
        else:
            body["employee_no"] = "Z" + mark.upper()
            body["employee"] = {"employee_name": name, "office_code": "L001", "email": address}
        response = new_api("internal", sample_admin()).call("POST", "/api/internal/users", body)
        assert response.status == 201, (response.status, response.text())
        user_id = psql(f"SELECT user_id FROM app_user WHERE login_id = {q(login_id)}")
        side = "portal" if hospital else "internal"
        user = types.SimpleNamespace(login_id=login_id, email=address, user_id=user_id, side=side, name=name,
                                     password=mailed_password(address))
        if ready:
            api = new_api(side, user)
            changed = api.call("POST", "/api/auth/password",
                               {"current_password": user.password, "new_password": PASSWORD})
            assert changed.status == 204, (changed.status, changed.text())
            # 準備で作ったセッションは残さない（画面のセッションの行数を仕様のとおりに数えるため）
            out = api.call("POST", f"/api/{side}/auth/logout", {"reason": "操作"})
            assert out.status == 204, (out.status, out.text())
            user.password = PASSWORD
        return user

    return make


# ---------------------------------------------------------------- 画面
def field(scope, name):
    """名前（必須の印が付いていてもよい）の入力の欄。"""
    pattern = re.compile("^" + re.escape(name) + r"\s*(必須)?$")
    return scope.get_by_label(pattern).and_(scope.locator("input, select, textarea"))


def button(scope, name):
    return scope.get_by_role("button", name=name, exact=True)


def control(scope, name):
    """ボタンかリンク。"""
    return button(scope, name).or_(scope.get_by_role("link", name=name, exact=True))


def confirm_dialog(page):
    """確認の窓の「はい（する事）」を押す（PA-23）。"""
    page.get_by_role("alertdialog", name=re.compile("確認")).get_by_role("button", name=re.compile("^はい")).click()


def close_window(page):
    """結果の窓（完了・エラー・注意）を閉じる。窓が出ている間は、後ろの画面を操作できない（PA-23）。"""
    button(page.get_by_role("dialog").or_(page.get_by_role("alertdialog")), "閉じる").click()


def more_field(search, name):
    """検索条件の欄。「ほかの条件」に入っている欄は、開いてから返す（PA-03）。"""
    if field(search, name).count() == 0:
        button(search, "ほかの条件").click()
    return field(search, name)


def shown_text(page) -> str:
    """画面に出ている案内（無ければ見出し）。エビデンスの actual に使う。"""
    texts = [t.strip() for t in page.get_by_role("alert").or_(page.get_by_role("status")).all_inner_texts()
             if t.strip()]
    return " / ".join(texts) or " / ".join(page.locator("h1, h2").all_inner_texts())


def sees(page, text) -> tuple[bool, str]:
    """text が画面に出るまで待つ。(出たか, 実際の文)。"""
    try:
        expect(page.get_by_text(text).first).to_be_visible()
    except AssertionError:
        return False, shown_text(page)
    page.get_by_text(text).first.scroll_into_view_if_needed()     # エビデンスの画像に文が写る位置にする
    return True, page.get_by_text(text).first.inner_text()


def settled(assertion) -> bool:
    """expect の待ちを真偽にする。"""
    try:
        assertion()
    except AssertionError:
        return False
    return True


def fill_login(page, login_id, password, side="internal"):
    page.goto(URLS[side] + route("SC-11"))
    field(page, "ログイン ID").fill(login_id)
    if password is not None:
        field(page, "パスワード").fill(password)
    button(page, "ログイン").click()


def ui_login(page, user, side=None, password=None):
    """ログインしてメニュー（仮のパスワードならパスワード変更）へ着くまで待つ。"""
    side = side or getattr(user, "side", "internal")
    fill_login(page, user.login_id, password or user.password, side)
    expect(page).to_have_url(re.compile(r"/(menu|password)$"))
    return page


def open_screen(page, screen, side="internal"):
    page.goto(URLS[side] + route(screen))
    return page


def menu_buttons(page):
    """メニューの分類の行の中のボタン（PA-24）。よく使う機能・知らせ・下のキーの帯（名前は「操作」）は数えない。"""
    return page.get_by_role("main").locator('[role=group]:not([aria-label="操作"])').get_by_role("button")


def menu_link(page, name):
    """分類の行の中の、機能の入口。「準備中」が添えてあってもよい。"""
    pattern = re.compile("^" + re.escape(name) + r"\s*(準備中)?$")
    return page.get_by_role("main").get_by_role("group").get_by_role("button", name=pattern)


def select_user(page, login_id):
    """利用者・権限管理で 1 人を探して選ぶ。"""
    search = page.get_by_role("search").first
    field(search, "氏名").fill(login_id)
    field(search, "利用状態").select_option("")
    button(search, "探す").click()
    page.get_by_role("row").filter(has_text=login_id).click()
    expect(field(page, "ログイン ID").last).to_have_value(login_id)


def kit():
    """テストから使う補助の一式（conftest の名前は tests/conftest.py と重なるので、この名前で渡す）。"""
    return sys.modules[__name__]


sys.modules["e2e_access_kit"] = sys.modules[__name__]
