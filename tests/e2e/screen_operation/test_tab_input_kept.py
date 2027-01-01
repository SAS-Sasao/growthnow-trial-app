"""「読み直しても、ほかのタブの入力は残る」（商品マスタ登録・医療機関マスタ登録・営業日カレンダー登録）。

ログインは本物のサーバーで行い、開く 1 件の応答だけをここで決める（Server）。同時の更新・失敗・遅れを、いつも同じ順に起こすため。
Server と画面ごとの操作（CASES）は、入力が消えないことを見るほかの試験（test_reload_failure.py など）も使う。
"""
from __future__ import annotations

import datetime
import re
import types

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import IT, LOGINS, URLS, button, field, press, windows

FEATURE = "sales/screen_operation.feature"
CONFLICT = (409, {"code": "VERSION_CONFLICT", "message": "x"})
BROKEN = (500, {"code": "INTERNAL_ERROR", "message": "x"})
BOTH = "情報システム部と物流を兼ねる人"


def bind(name):
    return lambda fn: pytest.mark.e2e(scenario(FEATURE, name)(fn))


@bind("読み直しても、ほかのタブの入力は残る")
def test_ほかのタブの入力は残る():
    pass


# ---------------------------------------------------------------- サーバーの応答
class Server:
    """1 件の応答を決める。calls は受けた呼び出し、hold に入れた種類（PUT など）の応答は release まで返さない。"""

    def __init__(self, page):
        self.page, self.calls, self.hold, self.held = page, [], set(), []

    def on(self, method, path, answer):
        """answer は (状態, 本文) か、要求を受けてそれを返す関数。後から決めた物が先に当たる。"""

        def handle(route):
            request = route.request
            if request.method != method:
                route.fallback()
                return
            self.calls.append((method, request.url, request.post_data_json if request.post_data else None))
            status, body = answer(request) if callable(answer) else answer
            if method in self.hold:
                self.held.append((route, status, body))
            else:
                route.fulfill(status=status, json=body)

        self.page.route(re.compile(path), handle)

    def release(self, method):
        """待たせている応答を返し、この後の同じ種類は待たせない。"""
        self.hold.discard(method)
        for route, status, body in self.held:
            route.fulfill(status=status, json=body)
        self.held.clear()

    def sent(self, *methods):
        return [c for c in self.calls if c[0] in methods]


def page_of(items):
    return 200, {"items": items, "total": len(items), "page": 1, "size": 50}


PRODUCT = {
    "product_code": "P0000001", "product_name": "架空の商品", "product_name_kana": "カクウ", "specification": "元の規格",
    "class_code": "1", "sales_unit": "箱", "base_unit": "個", "units_per_sales_unit": 10, "lot_managed": False,
    "serial_managed": False, "expiry_managed": False, "tax_code": "T10", "sales_status": "販売中", "standard_price": 1000, "version": 1,
    "standard_prices": [{"valid_from": "2026-01-01", "valid_to": "9999-12-31", "standard_price": 1000, "version": 1}]}
INSTITUTION = {
    "institution_code": "H0001", "institution_name": "架空の病院", "institution_name_kana": "カクウビョウイン", "institution_type": "病院",
    "billing_code": "B0001", "office_code": "L001", "closing_day_type": "月末", "invoice_mail_required": True, "lot_on_invoice": True,
    "consignment_enabled": False, "web_order_enabled": True, "edi_enabled": False, "address": "架空の住所", "phone_no": "00-0000-0001",
    "trade_status": "取引中", "version": 1, "licenses": [],
    "destinations": [{"destination_code": "D0001", "destination_name": "本館", "address": "架空の納品先", "center_code": "C001",
                      "destination_status": "利用中", "version": 1}]}


def calendar_of(saved):
    """登録の無い年の既定の暦（月〜金が営業日）に、保存した日を重ねる。"""

    def answer(request):
        year = int(re.search(r"year=(\d+)", request.url)[1])
        days, centers = [], []
        for n in range(366):
            day = datetime.date(year, 1, 1) + datetime.timedelta(n)
            if day.year != year:
                break
            key, week = day.isoformat(), day.weekday() < 5
            days.append({"calendar_date": key, "is_business_day": week, "holiday_name": None, "is_default": True, **saved.get(key, {})})
            centers.append({"calendar_date": key, "is_operating": week, "is_default": True})
        return 200, {"days": days, "center_operating_days": centers}

    return answer


# ---------------------------------------------------------------- タブ
def tab(page, name):
    return page.get_by_role("tab", name=re.compile("^" + re.escape(name)))


def open_tab(page, name):
    tab(page, name).click()
    expect(tab(page, name)).to_have_attribute("aria-selected", "true")


def panel(page, name):
    return page.get_by_role("tabpanel", name=re.compile("^" + re.escape(name)))


def first_day(page, tab_name, word):
    """そのタブの 1 月の、チェックの入った最初の日の欄。押しても同じ日を指すように、日付で引き直す。"""
    checked = panel(page, tab_name).get_by_role("checkbox", name=re.compile(f" {word}$"), checked=True).first
    return panel(page, tab_name).get_by_role("checkbox", name=checked.get_attribute("aria-label"), exact=True)


class Record:
    """1 件を読み、変更を受ける画面。values は、タブごとの欄と、入れる値と、欄を離れた後の見え方（入れた値と違うときだけ）。"""

    def __init__(self, path, api, data, values, newer):
        self.path, self.api, self.values = path, api, values
        self.data, self.newer = dict(data), newer

    def install(self, server):
        self.server = server
        server.on("GET", self.api + "$", lambda _: (200, self.data))
        server.on("PUT", self.api + "$", self.save)

    def save(self, request):
        body = request.post_data_json
        self.data = {**self.data, **{k: v for k, v in body.items() if k in self.data}, "version": self.data["version"] + 1}
        return 200, {}

    def updated_by_other(self):
        self.data = {**self.data, **self.newer, "version": self.data["version"] + 1}
        self.server.on("PUT", self.api + "$", CONFLICT)

    def unreadable(self):
        self.server.on("GET", self.api + "$", BROKEN)

    def box(self, page, name):
        return field(panel(page, name), self.values[name][0])

    def edit(self, page, name):
        self.box(page, name).fill(self.values[name][1])

    def expect_edited(self, page, name):
        expect(self.box(page, name)).to_have_value(self.values[name][-1])

    def expect_latest(self, page, name):
        expect(self.box(page, name)).to_have_value(*self.newer.values())


class Calendar:
    """営業日カレンダー登録。欄は、それぞれのタブの 1 月の最初の営業日（稼働日）のチェック。"""

    path, api = "/sc-35", r"/api/internal/business-calendar"
    words = {"営業日カレンダー": "営業日", "センター稼働日": "稼働"}

    def __init__(self):
        self.saved, self.boxes = {}, {}

    def install(self, server):
        self.server = server
        server.on("GET", self.api + r"\?", calendar_of(self.saved))
        server.on("PUT", self.api + "$", self.save)

    def save(self, request):
        for day in request.post_data_json.get("days", []):
            self.saved[day["calendar_date"]] = {**day, "version": 1, "is_default": False}
        return 200, {}

    def updated_by_other(self):
        self.server.on("PUT", self.api + "$", CONFLICT)

    def unreadable(self):
        self.server.on("GET", self.api + r"\?", BROKEN)

    def edit(self, page, name):
        self.boxes[name] = first_day(page, name, self.words[name])
        self.boxes[name].uncheck()

    def expect_edited(self, page, name):
        expect(self.boxes[name]).not_to_be_checked()

    def expect_latest(self, page, name):
        expect(self.boxes[name]).to_be_checked()


CASES = {
    "商品マスタ登録": lambda: Record(
        "/sc-07?code=P0000001", r"/api/internal/products/P0000001", PRODUCT,
        {"商品": ("規格", "直した規格"), "標準単価の履歴": ("標準単価", "1200", "1,200.00")}, {"specification": "ほかの人の規格"}),
    "医療機関マスタ登録": lambda: Record(
        "/sc-06?code=H0001", r"/api/internal/institutions/H0001", INSTITUTION,
        {"基本": ("電話番号", "00-0000-9999"), "納品先": ("納品先名", "直しかけの納品先")}, {"phone_no": "00-0000-7777"}),
    "営業日カレンダー登録": Calendar,
}


def enter(sign_in, who, path, install):
    """利用者でログインし、応答を決めてから画面を開く。"""
    page = sign_in(LOGINS.get(who, IT), "SC-14")
    if who == BOTH:
        me = {"user_id": "U0", "user_type": "社員", "display_name": "架空 兼務", "roles": ["IT_ADMIN", "LOGISTICS"], "screens": ["SC-35"],
              "session_expires_at": None, "password_change_required": False}
        page.route(re.compile(r"/api/internal/me$"), lambda r: r.fulfill(json=me))
    server = Server(page)
    install(server)
    page.goto(URLS["internal"] + path)
    page.wait_for_load_state("networkidle")
    return page, server


def edit_both(sign_in, who, screen, name, other):
    """ほかのタブに入力を残してから、name のタブを直す。"""
    case = CASES[screen]()
    page, server = enter(sign_in, who, case.path, case.install)
    for each in (other, name):
        open_tab(page, each)
        case.edit(page, each)
    return types.SimpleNamespace(page=page, server=server, screen=case)


# ---------------------------------------------------------------- 読み直す
@given(parsers.re(r"(?P<who>.+?)が(?P<screen>\S+登録)で、「(?P<other>.+?)」のタブに入力を残したまま「(?P<name>.+?)」のタブを保存し、"
                  r"ほかの人の更新とぶつかっている"), target_fixture="opened")
def _conflict(sign_in, who, screen, other, name):
    opened = edit_both(sign_in, who, screen, name, other)
    opened.screen.updated_by_other()
    press(opened.page, "F9")
    expect(windows(opened.page)).to_contain_text("他の人が先に更新しました")
    button(windows(opened.page), "閉じる").click()
    return opened


@when("その人が「読み直す」を選ぶ")
def _reload(opened):
    button(opened.page, "読み直す").click()


@then(parsers.re(r"「(?P<name>.+?)」のタブは最新の中身になり、「入力中」の印が消える"))
def _latest(opened, name):
    opened.screen.expect_latest(opened.page, name)
    expect(tab(opened.page, name)).to_have_text(name)


@then(parsers.re(r"「(?P<name>.+?)」のタブの入力は残っている"))
def _kept(opened, name):
    open_tab(opened.page, name)
    opened.screen.expect_edited(opened.page, name)
    expect(tab(opened.page, name)).to_contain_text("入力中")
