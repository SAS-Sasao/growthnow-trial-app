"""「直しかけの欄が、ほかの人の直しと重なっていたら、上書きせずに知らせる」と「ほかの操作で版が上がっただけなら、直しかけの欄をそのまま保存できる」。

サーバーの応答は test_tab_input_kept.py の Server で決め、送られた版が今の版と違えば、本物と同じに VERSION_CONFLICT を返す（DC-253）。
"""
from __future__ import annotations

import re
import types

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, then, when

from e2e_screen_operation_kit import button, entry, field, press, window, windows
from test_tab_input_kept import CASES, CONFLICT, Calendar, bind, enter, open_tab, panel
from test_working_fields import SCREENS


@bind("直しかけの欄が、ほかの人の直しと重なっていたら、上書きせずに知らせる")
def test_ほかの人の直しと重なったら知らせる():
    pass


@bind("ほかの操作で版が上がっただけなら、直しかけの欄をそのまま保存できる")
def test_版が上がっただけなら保存できる():
    pass


class Sheet:
    """版が 1 つの画面。other は、直しかけの欄を送らないほかの操作。"""

    def __init__(self, make, name, api, other, overlap, latest):
        self.case, self.name, self.api, self.other = make(), name, api, other
        self.overlap, self.latest = overlap, latest
        self.path = self.case.path

    def install(self, server):
        self.case.install(server)
        server.on("GET", r"/api/internal/codes/distribution-centers$",
                  (200, {"items": [{"code": "C001", "name": "架空の物流センター", "active": True}]}))  # 手元の DB の中身に頼らない
        server.on("POST", self.api, self._raise)
        server.on("PUT", self.case.api + "$", self._put)

    def _raise(self, _):
        self.case.data = {**self.case.data, "version": self.case.data["version"] + 1}
        return 200, {}

    def _put(self, request):
        return self.case.save(request) if request.post_data_json["version"] == self.case.data["version"] else CONFLICT

    def edit(self, page):
        if hasattr(self.case, "ready"):
            self.case.ready(page)
        else:
            open_tab(page, self.name)
        self.case.edit(page, self.name)

    def fixed_by_other(self):
        self.case.data = {**self.case.data, **self.overlap, "version": self.case.data["version"] + 1}

    def operate(self, page):
        self.other(page)

    def save(self, page):
        if not hasattr(self.case, "ready"):
            open_tab(page, self.name)
        self.case.expect_edited(page, self.name)
        press(page, "F9")

    def stored(self):
        return {key: self.case.data[key] for key in self.overlap}

    def expect_latest(self, page):
        expect(self.case.box(page, self.name)).to_have_value(self.latest)


class Days:
    """日ごとに版を持つ暦。ほかの操作は、センター稼働日のタブの保存。"""

    path = Calendar.path
    newer = {"is_business_day": False, "holiday_name": "ほかの人の休み", "is_default": False, "version": 1}

    def __init__(self):
        self.case = Calendar()

    def install(self, server):
        self.case.install(server)
        server.on("PUT", self.case.api + "$", self._put)
        server.on("PUT", r"/api/internal/center-operating-days$", (200, {}))

    def _put(self, request):
        days = request.post_data_json.get("days", [])
        same = all(d.get("version") == self.case.saved.get(d["calendar_date"], {}).get("version") for d in days)
        return self.case.save(request) if same else CONFLICT

    def edit(self, page):
        self.case.edit(page, "営業日カレンダー")
        self.day = self.case.boxes["営業日カレンダー"].get_attribute("aria-label").split()[0]
        year = re.search(r"year=(\d+)", self.case.server.sent("GET")[-1][1])[1]
        month, date = re.findall(r"\d+", self.day)[-2:]
        self.key = f"{year}-{int(month):02}-{int(date):02}"

    def fixed_by_other(self):
        self.case.saved[self.key] = dict(self.newer)

    def operate(self, page):
        open_tab(page, "センター稼働日")
        self.case.edit(page, "センター稼働日")
        press(page, "F9")

    def save(self, page):
        open_tab(page, "営業日カレンダー")
        self.case.expect_edited(page, "営業日カレンダー")
        press(page, "F9")

    def stored(self):
        return self.case.saved[self.key]

    @property
    def overlap(self):
        return self.newer

    def expect_latest(self, page):
        expect(panel(page, "営業日カレンダー").get_by_label(f"{self.day} の祝日名", exact=True)).to_have_value("ほかの人の休み")


def add_price(page):
    open_tab(page, "標準単価の履歴")
    prices = panel(page, "標準単価の履歴")
    field(prices, "標準単価").fill("1200")
    field(prices, "適用開始日").fill("2027-04-01")
    press(page, "F9")
    button(windows(page), "はい（足す）").click()


def add_destination(page):
    open_tab(page, "納品先")
    for name, value in (("納品先コード", "D0009"), ("納品先名", "架空の別館"), ("納品先の住所", "架空の納品先")):
        field(panel(page, "納品先"), name).fill(value)
    field(panel(page, "納品先"), "出荷物流センター").select_option("C001")
    press(page, "F9")


def issue_password(page):
    button(entry(page), "仮のパスワードを発行").click()
    button(windows(page), "はい（発行する）").click()


MAKES = {
    "商品マスタ登録": lambda: Sheet(CASES["商品マスタ登録"], "商品", r"/standard-prices$", add_price,
                             {"specification": "ほかの人の規格"}, "ほかの人の規格"),
    "医療機関マスタ登録": lambda: Sheet(CASES["医療機関マスタ登録"], "基本", r"/destinations$", add_destination,
                               {"phone_no": "00-0000-7777"}, "00-0000-7777"),
    "利用者・権限管理": lambda: Sheet(SCREENS["利用者・権限管理"][0], "", r"/temporary-password$", issue_password,
                              {"employee": {"employee_name": "架空 ほかの人", "office_code": "L001", "email": "e9@example.invalid",
                                            "employment_status": "在籍"}}, "架空 ほかの人"),
    "営業日カレンダー登録": Days,
}


def start(sign_in, who, screen):
    sheet = MAKES[screen]()
    page, server = enter(sign_in, who, sheet.path, sheet.install)
    sheet.edit(page)
    return types.SimpleNamespace(page=page, server=server, sheet=sheet)


@given(parsers.re(r"(?P<who>.+?)が(?P<screen>商品マスタ登録|医療機関マスタ登録|営業日カレンダー登録|利用者・権限管理)で(?P<name>.+?)を直しかけている間に、"
                  r"ほかの人が同じ欄を直して保存している"), target_fixture="draft")
def _overlapped(sign_in, who, screen, name):
    draft = start(sign_in, who, screen)
    draft.sheet.fixed_by_other()
    return draft


@given(parsers.re(r"(?P<who>.+?)が(?P<screen>商品マスタ登録|医療機関マスタ登録|営業日カレンダー登録|利用者・権限管理)で(?P<name>.+?)を直しかけていて、"
                  r"ほかの人は直していない"), target_fixture="draft")
def _alone(sign_in, who, screen, name):
    return start(sign_in, who, screen)


@when(parsers.re(r"その人が(?P<other>標準単価を足して|納品先を足して|センター稼働日を保存して|仮のパスワードを発行して)から、直しかけの欄を保存する"))
def _save_after_other(draft, other):
    draft.sheet.operate(draft.page)
    expect(window(draft.page, "完了")).to_be_visible()
    button(windows(draft.page), "閉じる").click()
    draft.sheet.save(draft.page)


@then("「他の人が先に更新しました」のエラーの窓が出て、ほかの人の直しはサーバーに残っている")
def _told(draft):
    expect(windows(draft.page)).to_contain_text("他の人が先に更新しました")
    assert draft.sheet.stored() == draft.sheet.overlap


@then("「読み直す」を選ぶと、その欄はほかの人の直した値になる")
def _latest(draft):
    button(windows(draft.page), "閉じる").click()
    button(draft.page, "読み直す").click()
    draft.sheet.expect_latest(draft.page)


@then("完了の窓が出て、直した値が 1 回で保存されている")
def _saved(draft):
    expect(window(draft.page, "完了")).to_be_visible()
    button(windows(draft.page), "閉じる").click()
    puts = [c for c in draft.server.sent("PUT") if "center-operating-days" not in c[1]]
    assert len(puts) == 1


@pytest.mark.e2e
def test_ほかの人が別の欄を直しただけなら_その直しを残して保存できる(sign_in):
    """重なっていないので、直しかけの欄は自分の値、ほかの欄はほかの人の値で保存する。"""
    draft = start(sign_in, "営業事務", "医療機関マスタ登録")
    case = draft.sheet.case
    case.data = {**case.data, "address": "ほかの人の住所", "version": 2}
    _save_after_other(draft, "")
    _saved(draft)
    assert (case.data["address"], case.data["phone_no"]) == ("ほかの人の住所", "00-0000-9999")


@pytest.mark.e2e
def test_読み直した後は_直し直して保存できる(sign_in):
    """前の版を持ち続けて、保存できないままにならない。"""
    draft = start(sign_in, "営業事務", "医療機関マスタ登録")
    draft.sheet.fixed_by_other()
    _save_after_other(draft, "")
    _told(draft)
    _latest(draft)
    draft.sheet.edit(draft.page)
    press(draft.page, "F9")
    expect(window(draft.page, "完了")).to_be_visible()
    assert draft.sheet.case.data["phone_no"] == "00-0000-9999"
