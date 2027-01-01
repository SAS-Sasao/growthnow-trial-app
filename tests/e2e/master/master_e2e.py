"""sales/master の画面を通す確かめの共有の補助と fixture。

利用者の登録・ログイン・DB の確認・エビデンスの書き方は tests/e2e/access/ のものを読み込んで使う（写さない）。
使うコードは回ごとに作る（何度回しても同じ結果になり、ファイルを並べて回しても当たらない）。
1 行だけの表（発行元設定）・年ごとの暦・ジョブのロックは exclusive() で順にする。
fixture は各テストのファイルが読み込む。
"""
from __future__ import annotations

import contextlib
import datetime as dt
import fcntl
import html
import importlib.util
import json
import pathlib
import random
import re
import string
import subprocess
import sys
import time
import uuid

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[3]
ACCESS = ROOT / "tests/e2e/access"


def _load(name, path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


if str(ACCESS) not in sys.path:
    sys.path.append(str(ACCESS))     # access の補助が読み込む evidence を引けるようにする
base = sys.modules.get("e2e_access_kit") or _load("e2e_access_base", ACCESS / "conftest.py")
confirm_dialog, close_window, more_field = base.confirm_dialog, base.close_window, base.more_field

# access のエビデンスの書き方を、別の読み込みとして master の置き場所に向ける
ev_module = _load("master_evidence", ACCESS / "evidence.py")
OUT = ROOT / "out/evidence/master"
ev_module.OUT = OUT
ev_module.RESULTS = OUT / "results.jsonl"


def _write_run(browser_version, commit, started, finished):
    data = {"spec_tag": "spec/v1", "commit": commit, "feature": "master", "executor": "e2e（Playwright）",
            "env": f"Chromium {browser_version}・1280×800・ライト", "started": started, "finished": finished}
    ev_module._replace(OUT / "run.json", json.dumps(data, ensure_ascii=False, indent=2) + "\n")


ev_module._write_run = _write_run

field, button, psql, q, scalar = base.field, base.button, base.psql, base.q, base.scalar
shown_text, ui_login, URLS = base.shown_text, base.ui_login, base.URLS
new_api, new_page, page, make_user = base.new_api, base.new_page, base.page, base.make_user


# ---------------------------------------------------------------- fixture
@pytest.fixture(scope="module")
def playwright():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="module")
def browser(playwright):
    chromium = playwright.chromium.launch()
    started = ev_module.now()
    ev_module.run_info(chromium.version, started)
    yield chromium
    ev_module.run_info(chromium.version, started, ev_module.now())
    chromium.close()


@pytest.fixture
def setup(make_user, new_api):
    return Setup(make_user, new_api)


# ---------------------------------------------------------------- エビデンス
class Case:
    """結合テストの 1 パターン。期待は NG でも行を残して先へ進み、終わりにまとめて落とす。"""

    def __init__(self, it, pattern):
        self.evidence = ev_module.Evidence(it, pattern)
        self.name = f"{it} {pattern}"
        self.failures = []

    def __enter__(self):
        return self

    def __exit__(self, kind, value, traceback):
        if kind is None:
            assert not self.failures, f"{self.name}: " + " / ".join(self.failures)
        return False

    def step(self, page, no, title=None):
        page.wait_for_load_state("networkidle")
        self.evidence.step(page, no, title)

    def expect(self, page, no, ok, actual, title=None):
        try:
            self.evidence.expect(page, no, bool(ok), actual, title)
        except AssertionError as error:
            self.failures.append(str(error))


def paper(page, title, text):
    """画面で見えないもの（API の応答・ジョブの出力）を白地の頁に出す（画像用）。"""
    page.set_content("<!doctype html><meta charset='utf-8'><body style='background:#fff;color:#000;"
                     f"font:14px monospace;padding:16px'><h1 style='font-size:18px'>{html.escape(title)}</h1>"
                     f"<pre style='white-space:pre-wrap'>{html.escape(text)}</pre></body>")
    return page


@contextlib.contextmanager
def exclusive(name):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT.parent / f".master-{name}.lock", "a+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


# ---------------------------------------------------------------- 値
def mark(n=8):
    return "".join(random.choices(string.digits, k=n))


def letters(n):
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=n))


def code(prefix, length=10):
    return prefix + mark(length - len(prefix))


def gtin():
    return "0" + mark(13)


# ---------------------------------------------------------------- 共通の架空データ
AUDIT = "'BATCH', 'E2E', 'BATCH', 'E2E'"
COLS = "created_by, created_program, updated_by, updated_program"


def office(code_, name):
    psql(f"INSERT INTO sales_office (office_code, office_name, office_type, {COLS}) VALUES "
         f"({q(code_)}, {q(name)}, '営業所', {AUDIT}) ON CONFLICT DO NOTHING")


def common_data():
    office("S01", "本社営業所")
    psql(f"INSERT INTO distribution_center (center_code, center_name, saturday_open, center_status, {COLS}) VALUES "
         f"('C01', '第 1 物流センター', false, '稼働', {AUDIT}) ON CONFLICT DO NOTHING")


def user(make_user, role, name, office_code="S01"):
    """役割 1 つの利用者を登録し、社員の営業所を合わせる。"""
    common_data()
    made = make_user([role], name=name)
    made.employee_no = psql(f"SELECT employee_no FROM app_user WHERE user_id = {q(made.user_id)}")
    psql(f"UPDATE employee SET office_code = {q(office_code)} WHERE employee_no = {q(made.employee_no)}")
    return made


# ---------------------------------------------------------------- API（準備と、仕様が API を直接呼ぶ操作）
def ok(response):
    assert response.status in (200, 201, 204), (response.status, response.text())
    return response


def problem(response):
    """(状態コード, code, 文, 白地の頁に出す全文)"""
    try:
        body = response.json()
    except Exception:  # noqa: BLE001  本文が JSON でない応答
        body = {}
    text = body.get("detail") or body.get("message") or body.get("title") or ""
    return response.status, body.get("code"), text, f"{response.status} {response.text()}"


class Setup:
    """準備のデータを API で作る。役割ごとの利用者は初めに使うときに作る。"""

    def __init__(self, make_user, new_api):
        self.make_user, self.new_api = make_user, new_api
        self.users, self.apis = {}, {}

    def who(self, key, role, name, office_code="S01"):
        if key not in self.users:
            self.users[key] = user(self.make_user, role, name, office_code)
        return self.users[key]

    def api(self, key):
        if key not in self.apis:
            self.apis[key] = self.new_api("internal", self.users[key])
        return self.apis[key]

    def keiri(self, key="経理1"):
        self.who(key, "ACCOUNTING", "経理 " + key[-1])
        return self.api(key)

    def jimu(self, key="営業事務1", office_code="S01"):
        self.who(key, "SALES_ADMIN", "営業事務 " + key[-1], office_code)
        return self.api(key)

    def shohin(self, key="商品部1"):
        self.who(key, "PRODUCT", "商品部 " + key[-1])
        return self.api(key)

    def shocho(self, key="所長1", office_code="S01"):
        self.who(key, "BRANCH_MANAGER", "所長 " + key[-1], office_code)
        return self.api(key)

    def hinsho(self):
        self.who("品証1", "QA_REGULATORY", "品証 1")
        return self.api("品証1")

    def billing(self, billing_type="医療機関ごと", closing=None, name="テスト請求先"):
        body = {"billing_code": code("B"), "billing_name": name, "billing_type": billing_type,
                "postal_code": "000-0000", "address": "架空の住所"}
        if closing:
            body["closing_day_type"] = closing
        ok(self.keiri().call("POST", "/api/internal/billing-parties", body))
        return body["billing_code"]

    def institution(self, billing=None, name="テスト病院", office_code="S01", **more):
        body = {"institution_code": code("H"), "institution_name": name, "institution_name_kana": "テストビョウイン",
                "institution_type": "病院", "billing_code": billing or self.billing(), "office_code": office_code,
                "closing_day_type": "月末", "trade_status": "取引中", **more}
        ok(self.jimu().call("POST", "/api/internal/institutions", body))
        return body["institution_code"]

    def destination(self, institution, number):
        dest = f"{institution}-{number:02d}"
        ok(self.jimu().call("POST", f"/api/internal/institutions/{institution}/destinations",
                            {"destination_code": dest, "destination_name": f"納品先 {number}", "address": "架空の住所",
                             "center_code": "C01", "destination_status": "利用中"}))
        return dest

    def product(self, price="30000.00", valid_from="2028-02-01", **more):
        body = {"product_code": code("P"), "product_name": "テスト品 Z", "class_code": "02", "sales_unit": "箱",
                "base_unit": "個", "units_per_sales_unit": 10, "lot_managed": True, "serial_managed": False,
                "expiry_managed": True, "tax_code": "T010", "sales_status": "販売中", **more}
        ok(self.shohin().call("POST", "/api/internal/products", body))
        if price:
            self.standard(body["product_code"], valid_from, price)
        return body["product_code"]

    def standard(self, product, valid_from, price):
        ok(self.shohin().call("POST", f"/api/internal/products/{product}/standard-prices",
                              {"valid_from": valid_from, "standard_price": float(price)}))

    def contract(self, institution, product, valid_from, price, valid_to=None, approve=False):
        body = {"institution_code": institution, "product_code": product, "valid_from": valid_from,
                "contract_price": float(price)}
        if valid_to:
            body["valid_to"] = valid_to
        ok(self.jimu().call("POST", "/api/internal/contract-prices", body))
        path = f"/api/internal/contract-prices/{institution}/{product}/{valid_from}"
        if approve:
            ok(self.shocho().call("POST", path + "/approve", {"version": 1}))
        return path


# ---------------------------------------------------------------- DB
def row(sql):
    found = psql(sql)
    return found.split("|") if found else []


def writes(*users_):
    """登録・変更の操作記録の行数。"""
    ids = ", ".join(q(u.user_id) for u in users_)
    return scalar(f"SELECT count(*) FROM operation_log WHERE user_id IN ({ids}) "
                  "AND operation_type IN ('登録', '変更') AND result = '成功'")


@contextlib.contextmanager
def trigger(table, when, body="RAISE EXCEPTION 'e2e: broken'", event="INSERT"):
    """when に当たる行だけに効くトリガー（ほかのテストの行には当たらない）。"""
    name = f"e2e_master_{uuid.uuid4().hex[:8]}"
    psql(f"CREATE FUNCTION {name}() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN {body}; RETURN NEW; END $$;\n"
         f"CREATE TRIGGER {name} BEFORE {event} ON {table} FOR EACH ROW WHEN ({when}) EXECUTE FUNCTION {name}();")
    try:
        yield
    finally:
        psql(f"DROP FUNCTION IF EXISTS {name}() CASCADE")


def no_operation_log(who):
    """who の操作記録を書けなくする。"""
    return trigger("operation_log", f"NEW.user_id = {q(who.user_id)}")


def wait_until(check_, tries=100):
    for _ in range(tries):
        if check_():
            return
        time.sleep(0.1)
    raise AssertionError("待っていた状態にならない")


@contextlib.contextmanager
def held(sql, seconds=30):
    """別の接続で sql（行のロックかアドバイザリロック）を持ったままにする。抜けるときに切る。"""
    tag = f"e2e-hold-{uuid.uuid4().hex[:8]}"
    process = subprocess.Popen(
        ["docker", "compose", "exec", "-T", "db", "sh", "-c",
         'psql -U postgres -d "${POSTGRES_DB:-growthnow}" -v ON_ERROR_STOP=1 -q -At'],
        cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True)
    process.stdin.write(f"SET application_name = '{tag}';\nBEGIN;\n{sql};\nSELECT pg_sleep({seconds});\nROLLBACK;\n")
    process.stdin.close()
    sleeping = (f"SELECT count(*) FROM pg_stat_activity WHERE application_name = '{tag}' "
                "AND wait_event = 'PgSleep'")
    try:
        wait_until(lambda: scalar(sleeping) == 1)
        yield
    finally:
        psql(f"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name = '{tag}'")
        process.wait(timeout=30)


# ---------------------------------------------------------------- ジョブ
def in_api(*args, stdin=None):
    """api のコンテナの中で動かす。(終了コード, 出力)。"""
    done = subprocess.run(["docker", "compose", "exec", "-T", "api", *args], cwd=ROOT, input=stdin,
                          capture_output=True, text=True, check=False)
    return done.returncode, (done.stdout + done.stderr).strip()


# ---------------------------------------------------------------- 画面
def open_path(page, path):
    page.goto(URLS["internal"] + path)
    page.wait_for_load_state("networkidle")
    return page


def login(new_page, who):
    page = new_page()
    ui_login(page, who, "internal")
    return page


def fill(page, name, value):
    field(page, name).fill(value)


def choose(page, name, **option):
    field(page, name).select_option(**option)


def code_field(part, name, value):
    """part は画面か、画面の中の区画。"""
    field(part, name).fill(value)
    field(part, name).press("Tab")
    getattr(part, "page", part).wait_for_load_state("networkidle")


def check(page, name, on=True):
    page.get_by_role("checkbox", name=re.compile("^" + re.escape(name))).set_checked(on)


def section(page, title):
    return page.get_by_role("region", name=title, exact=True)


def _tab(page, name):
    """区画のタブ（PA-27）。名前の後に「入力中」か「誤り N 件」が続くことがある。"""
    return page.get_by_role("tab", name=re.compile("^" + re.escape(name)))


def open_tab(page, name):
    """押せるようになったタブを開く。"""
    expect(_tab(page, name)).not_to_have_attribute("aria-disabled", "true")
    _tab(page, name).click()
    expect(_tab(page, name)).to_have_attribute("aria-selected", "true")


def panel(page, name):
    return page.get_by_role("tabpanel", name=re.compile("^" + re.escape(name)))


def press(page, name):
    """ボタンを押して、呼んだ API が終わるまで待つ。"""
    button(page, name).click()
    page.wait_for_load_state("networkidle")


def pressed(page, name, method="POST", part="/api/internal/"):
    """ボタンを押して、API の応答 (状態コード, code) を取る。送らなければ失敗する。"""
    with page.expect_response(lambda r: r.request.method == method and part in r.url, timeout=20000) as info:
        button(page, name).click()
    response = info.value
    error = response.json().get("code") if response.status >= 400 else None
    page.wait_for_load_state("networkidle")
    return response.status, error


def message(page, text, timeout=5000):
    """text が画面に出るまで待つ。(出たか, 画面の文)。"""
    found = page.get_by_text(text).first
    try:
        expect(found).to_be_visible(timeout=timeout)
    except AssertionError:
        return False, shown_text(page)
    found.scroll_into_view_if_needed()
    return True, found.inner_text()


TODAY = dt.date.today().isoformat()
INVALID = "入力に誤りがあります。印の付いた欄を直してください"
CONFLICT = "他の人が先に更新しました。読み直してから、もう一度操作してください"
BUSY = "混み合っています。もう一度操作してください"
NOT_RECORDED = "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください"
