"""「処理の途中は入力の欄を直せず、選んでいる欄も変わらない」。保存の返事と、その後の読み直しの両方を待たせて見る（DC-250）。"""
from __future__ import annotations

import re
import types

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, then, when

from e2e_screen_operation_kit import bottom_bar, button, entry, field, press, rows, window, windows
from test_tab_input_kept import BOTH, CASES, Calendar, Record, bind, enter, first_day, open_tab, page_of, panel, tab

BILLING = {"billing_code": "B0001", "billing_name": "架空の請求先", "billing_type": "医療機関ごと", "postal_code": "000-0000",
           "address": "架空の住所", "institutions": [], "version": 1}
ISSUER = {"registered": True, "issuer_name": "架空の発行元", "postal_code": "000-0000", "address": "架空の住所", "phone_no": "00-0000-0000",
          "registration_no": "T0000000000000", "bank_name": "架空銀行", "bank_branch_name": "本店", "deposit_type": "普通",
          "account_no": "0000000", "account_holder": "カクウ", "payment_due_months": 1, "version": 1}
CONTRACT = {"institution_code": "H0001", "institution_name": "架空の病院", "product_code": "P0000001", "product_name": "架空の商品",
            "valid_from": "2027-04-01", "valid_to": "9999-12-31", "contract_price": 900, "standard_price": 1000,
            "approval_status": "入力", "entered_by": "U2", "version": 1}
USER = {"user_id": "U0000009", "user_type": "社員", "login_id": "e9@example.invalid", "version": 1, "user_status": "利用中",
        "employee_no": "Z9", "roles": [{"role_code": "SALES_ADMIN", "role_name": "営業事務"}], "locked": False, "password_managed": True,
        "employee": {"employee_name": "架空 社員", "office_code": "L001", "email": "e9@example.invalid", "employment_status": "在籍"}}


@bind("処理の途中は入力の欄を直せず、選んでいる欄も変わらない")
def test_処理の途中は直せない():
    pass


class Sheet(Record):
    """区画が 1 つの登録の画面。"""

    def box(self, page, name):
        return field(page.get_by_role("main"), self.values[name][0])


class Contract(Sheet):
    def install(self, server):
        self.server = server
        server.on("GET", r"/api/internal/contract-prices\?", lambda _: page_of([self.data]))
        server.on("PUT", r"/api/internal/contract-prices/", self.save)


class User(Sheet):
    def install(self, server):
        super().install(server)
        server.on("GET", r"/api/internal/users\?", lambda _: page_of([
            {**self.data, "display_name": "架空 社員", "roles": ["SALES_ADMIN"], "last_login_at": None}]))

    def save(self, request):
        employee = {**self.data["employee"], **request.post_data_json["employee"]}
        self.data = {**self.data, "employee": employee, "version": self.data["version"] + 1}
        return 200, {}

    def box(self, page, name):
        return field(entry(page), self.values[name][0])

    def ready(self, page):
        rows(page).first.click()
        expect(entry(page)).to_contain_text("e9@example.invalid")


SCREENS = {
    "商品マスタ登録": (CASES["商品マスタ登録"], "商品"),
    "医療機関マスタ登録": (CASES["医療機関マスタ登録"], "基本"),
    "請求先マスタ登録": (lambda: Sheet("/sc-29?code=B0001", r"/api/internal/billing-parties/B0001", BILLING, {"": ("住所", "直した住所")}, {}), ""),
    "契約単価登録": (lambda: Contract("/sc-08?institution=H0001&product=P0000001&from=2027-04-01", "", CONTRACT, {"": ("契約単価", "950.00")}, {}), ""),
    "請求書発行元設定": (lambda: Sheet("/sc-36", r"/api/internal/invoice-issuer", ISSUER, {"": ("住所", "直した住所")}, {}), ""),
    "利用者・権限管理": (lambda: User("/users", r"/api/internal/users/U0000009", USER, {"": ("氏名", "架空 直し")}, {}), ""),
}


def locked(box):
    """直せないことが読み上げに伝わるか（文字の欄は readonly、選ぶ欄とチェックは aria-readonly）。"""
    return box.evaluate("e => e.getAttribute('aria-readonly') === 'true' || (e.readOnly && !['checkbox', 'radio'].includes(e.type))")


@given(parsers.re(r"(?P<who>.+?)が(?P<screen>\S+?)で(?P<name>規格|電話番号|住所|契約単価|氏名|1 月の最初の営業日)を直し、"
                  r"サーバーの返事に時間がかかっている"), target_fixture="slow")
def _slow(sign_in, who, screen, name):
    if screen == "営業日カレンダー登録":
        case = Calendar()
        page, server = enter(sign_in, who, case.path, case.install)
        box = first_day(page, "営業日カレンダー", "営業日")
        box.uncheck()
        box.focus()
        slow = types.SimpleNamespace(value=lambda: box.is_checked(), retype=lambda: press(page, "Space"))
    else:
        make, tab_name = SCREENS[screen]
        case = make()
        page, server = enter(sign_in, who, case.path, case.install)
        if hasattr(case, "ready"):
            case.ready(page)
        box = case.box(page, tab_name)
        box.fill(case.values[tab_name][1])
        slow = types.SimpleNamespace(value=box.input_value, retype=lambda: (press(page, "End"), page.keyboard.type("9")))
    slow.page, slow.server, slow.box, slow.typed = page, server, box, slow.value()
    server.hold = {"PUT", "GET"}
    return slow


@when(parsers.re(r"その人が F9 を押し、返事を待つ間に.+をもう一度直そうとする"))
def _retype(slow):
    press(slow.page, "F9")
    expect(bottom_bar(slow.page).get_by_text("処理しています")).to_be_visible()
    slow.retype()


@then(parsers.re(r".+は送った値のままで、読み上げに直せないことが伝わり、選ばれたままである"))
def _unchanged(slow):
    def check():
        assert slow.value() == slow.typed
        assert locked(slow.box)
        expect(slow.box).to_be_focused()

    check()
    # 保存はできて、読み直しの返事を待っている間も同じ
    before = len(slow.server.sent("GET"))
    slow.server.release("PUT")
    for _ in range(50):
        if len(slow.server.sent("GET")) > before:
            break
        slow.page.wait_for_timeout(100)
    slow.retype()
    check()


@then(parsers.re(r"返事が来て窓を閉じると、.+をまた直せる"))
def _editable(slow):
    slow.server.release("GET")
    expect(window(slow.page, "完了")).to_be_visible()
    button(windows(slow.page), "閉じる").click()
    expect(slow.box).to_be_focused()
    assert slow.value() == slow.typed
    assert not locked(slow.box)
    slow.retype()
    assert slow.value() != slow.typed


@pytest.mark.e2e
def test_処理の途中は_選ぶ欄とチェックとほかの行も変えられない(sign_in):
    """文字の欄のほか。医療機関の種別・預託在庫有無と、納品先の一覧の行。"""
    case = CASES["医療機関マスタ登録"]()
    page, server = enter(sign_in, "営業事務", case.path, case.install)
    basic = panel(page, "基本")
    case.edit(page, "基本")
    server.hold = {"PUT"}
    press(page, "F9")
    kind, stock = field(basic, "医療機関種別"), basic.get_by_role("checkbox", name="預託在庫有無")
    assert locked(kind) and locked(stock)
    kind.focus()
    page.keyboard.press("ArrowDown")
    stock.focus()
    page.keyboard.press("Space")
    expect(kind).to_have_value("病院")
    expect(stock).not_to_be_checked()
    open_tab(page, "納品先")
    panel(page, "納品先").get_by_role("row").filter(has_text="D0001").click()
    expect(panel(page, "納品先")).to_contain_text("新しい納品先")
    server.release("PUT")
    expect(window(page, "完了")).to_be_visible()


@pytest.mark.e2e
def test_読み直しと暦を出すの返事を待つ間も_直せない(sign_in):
    case = Calendar()
    page, server = enter(sign_in, BOTH, case.path, case.install)
    box = first_day(page, "営業日カレンダー", "営業日")
    server.hold = {"GET"}
    press(page, "F3")
    expect(bottom_bar(page).get_by_text("処理しています")).to_be_visible()
    box.focus()
    press(page, "Space")
    expect(box).to_be_checked()
    server.release("GET")
    expect(bottom_bar(page).get_by_text("処理しています")).to_have_count(0)
    box.uncheck()
    expect(tab(page, "営業日カレンダー")).to_contain_text("入力中")
