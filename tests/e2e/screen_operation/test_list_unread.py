"""一覧と、登録した 1 件の読み込みの失敗（PA-02・PA-11。MSG-C26・C27。DC-254）。

一覧を出す画面の全部で、読み込めなかったことを 0 件と見分けられ、読み直せることを見る。サーバーの応答は test_tab_input_kept.py の Server で決める。
"""
from __future__ import annotations

import re
import types

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, then, when

from e2e_screen_operation_kit import button, entry, field, fill_new, press, route, window, windows
from test_tab_input_kept import BROKEN, CONFLICT, INSTITUTION, PRODUCT, bind, enter, open_tab, page_of
from test_working_fields import BILLING, CONTRACT, USER, Contract, User

NONE = re.compile("条件に合う.*はありません")
UNREAD = "一覧を読み込めませんでした。もう一度探してください。"
USERS, PRICES = r"/api/internal/users\?", r"/api/internal/contract-prices\?.*approval_status"
LOG = {"log_no": 1, "operated_at": "2027-01-01T00:00:00Z", "user_id": "U1", "display_name": "架空 社員", "login_id": "e9@example.invalid",
       "operation_type": "参照", "result": "成功", "function_id": "FN-043", "target_table": "app_user", "target_key": "K1", "operation_detail": "x"}


@bind("登録した利用者を読み込めなかったときも、「読み直す」で開ける")
def test_登録した利用者を読み直せる():
    pass


@bind("登録した契約単価を読み込めなくても、エラー案内の画面に替わらず、「読み直す」で開ける")
def test_登録した契約単価を読み直せる():
    pass


@bind("操作の後に一覧だけ読み込めなくても、一覧の行は残り、「読み直す」で最新になる")
def test_操作の後の一覧の失敗で行が残る():
    pass


@bind("「読み直す」で一覧だけ読み込めなかったときは、窓で知らせ、もう一度読み直せる")
def test_読み直しの一覧の失敗を知らせる():
    pass


@bind("探して読み込めなかったときは、0 件と言わずに、もう一度探せる")
def test_探した失敗を0件と言わない():
    pass


def listing(page):
    return page.get_by_role("main").get_by_role("table").locator("tbody tr")


def close(page, kind="エラー"):
    shown = window(page, kind)
    expect(shown).to_be_visible()
    expect(windows(page)).to_have_count(1)
    button(shown, "閉じる").click()
    expect(windows(page)).to_have_count(0)


# ---------------------------------------------------------------- 一覧と登録の欄のある画面
class Users(User):
    """一覧の氏名も、今の中身から出す。"""

    path, text, lists = "/users", "架空 直し", USERS

    def __init__(self):
        super().__init__(self.path, r"/api/internal/users/U0000009", USER, {"": ("氏名", self.text)}, {})

    def install(self, server):
        super().install(server)
        self.readable()

    def readable(self):
        self.server.on("GET", USERS, lambda _: page_of([
            {**self.data, "display_name": self.data["employee"]["employee_name"], "roles": ["SALES_ADMIN"], "last_login_at": None}]))

    def updated_by_other(self):
        self.text = "架空 ほかの人"
        self.data = {**self.data, "employee": {**self.data["employee"], "employee_name": self.text}, "version": 2}
        self.server.on("PUT", self.api + "$", CONFLICT)


class Prices(Contract):
    path, text, lists = "/sc-08?institution=H0001&product=P0000001&from=2027-04-01", "950", PRICES

    def __init__(self):
        super().__init__(self.path, "", CONTRACT, {"": ("契約単価", "950.00")}, {})

    def ready(self, page):
        expect(listing(page).first).to_be_visible()

    def readable(self):
        self.server.on("GET", PRICES, lambda _: page_of([self.data]))

    def updated_by_other(self):
        self.text = "870"
        self.data = {**self.data, "contract_price": 870, "version": 2}
        self.server.on("PUT", r"/api/internal/contract-prices/", CONFLICT)


BOTH = {"利用者・権限管理": Users, "契約単価登録": Prices}
ROW = r"(?P<screen>利用者・権限管理|契約単価登録)"


def edited(sign_in, who, screen):
    case = BOTH[screen]()
    page, server = enter(sign_in, who, case.path, case.install)
    case.ready(page)
    case.edit(page, "")
    return types.SimpleNamespace(page=page, server=server, case=case)


@given(parsers.re(r"(?P<who>.+?)が" + ROW + r"で一覧の 1 件を直し、サーバーは保存を受けるが、一覧を返せない"), target_fixture="at")
def _list_broken(sign_in, who, screen):
    at = edited(sign_in, who, screen)
    at.server.on("GET", at.case.lists, BROKEN)
    return at


@when("その人が F9 を押し、エラーの窓を閉じる")
def _save(at):
    press(at.page, "F9")
    close(at.page)


@given(parsers.re(r"(?P<who>.+?)が" + ROW + r"で、ほかの人の更新とぶつかり、サーバーが一覧を返せなくなっている"), target_fixture="at")
def _conflict(sign_in, who, screen):
    at = edited(sign_in, who, screen)
    at.case.updated_by_other()
    press(at.page, "F9")
    close(at.page)
    at.server.on("GET", at.case.lists, BROKEN)
    return at


@when("その人が「読み直す」を選ぶ")
def _reload(at):
    button(at.page, "読み直す").click()


@then("一覧の行は残っていて、0 件とは出ていない")
def _rows_kept(at):
    expect(listing(at.page).first).to_be_visible()
    expect(at.page.get_by_text(NONE)).to_have_count(0)


@then("エラーの窓が出て、一覧の行は残っていて、0 件とは出ていない")
def _told_and_kept(at):
    close(at.page)
    _rows_kept(at)


@then("サーバーが直った後に「読み直す」を選ぶと、一覧も最新の中身になる")
def _latest(at):
    at.case.readable()
    button(at.page, "読み直す").click()
    expect(listing(at.page).first).to_contain_text(at.case.text)
    expect(windows(at.page)).to_have_count(0)
    expect(button(at.page, "読み直す")).to_have_count(0)


# ---------------------------------------------------------------- 登録した 1 件
@given("情報システム部が新しい利用者の必要な欄を全部入れ、サーバーは登録を受けるが、登録した利用者を返せない", target_fixture="made")
def _new_user(sign_in):
    def install(server):
        server.on("GET", USERS, page_of([]))
        server.on("GET", r"/api/internal/users/U0000009$", BROKEN)
        server.on("POST", r"/api/internal/users$", (200, {"user_id": "U0000009", "version": 1}))

    page, server = enter(sign_in, "情報システム部", "/users", install)
    fill_new(page, name="架空 社員")
    return types.SimpleNamespace(page=page, server=server, button="利用者を登録", said="利用者を登録しました。",
                                 repair=lambda: server.on("GET", r"/api/internal/users/U0000009$", (200, USER)),
                                 opened=lambda: expect(entry(page)).to_contain_text("e9@example.invalid"))


@given("営業事務が新しい契約単価の必要な欄を全部入れ、サーバーは登録を受けるが、契約単価を返せない", target_fixture="made")
def _new_price(sign_in):
    def install(server):
        server.on("GET", r"/api/internal/institutions/H0001$", (200, INSTITUTION))
        server.on("GET", r"/api/internal/institutions\?", page_of([INSTITUTION]))
        server.on("GET", r"/api/internal/products/P0000001$", (200, PRODUCT))
        server.on("GET", r"/api/internal/products\?", page_of([PRODUCT]))
        server.on("GET", r"/api/internal/contract-prices\?", page_of([]))
        server.on("POST", r"/api/internal/contract-prices$", (200, {}))

    page, server = enter(sign_in, "営業事務", "/sc-08", install)
    area = page.get_by_role("region", name="契約単価", exact=True)
    for name, code in (("医療機関", "H0001"), ("商品", "P0000001")):
        field(area, name).fill(code)
        field(area, name).press("Tab")
    field(area, "適用開始日").fill("2027-04-01")
    field(area, "契約単価").fill("900")
    page.wait_for_load_state("networkidle")
    server.on("GET", r"/api/internal/contract-prices\?", BROKEN)
    return types.SimpleNamespace(page=page, server=server, button="契約単価を登録", said="契約単価を登録しました。",
                                 repair=lambda: server.on("GET", r"/api/internal/contract-prices\?", page_of([CONTRACT])),
                                 opened=lambda: expect(button(page, "契約単価を変更").first).to_be_visible())


@when(parsers.re(r"(情報システム部|営業事務)が F9 を押す"))
def _create(made):
    press(made.page, "F9")


@then(parsers.re(r"エラーの窓が 1 つだけ出て、登録できたことと「(?P<text>.+)」が書いてある"))
def _created(made, text):
    expect(window(made.page, "エラー")).to_contain_text(made.said.rstrip("。"))
    expect(window(made.page, "エラー")).to_contain_text(text)
    close(made.page)


def reload_focused(made):
    expect(button(made.page, "読み直す")).to_be_focused()
    expect(button(made.page, made.button)).to_have_count(0)
    press(made.page, "F9")
    assert len(made.server.sent("POST")) == 1


@then("窓を閉じると「読み直す」のボタンが選ばれ、同じ利用者をもう一度登録するボタンは無い")
def _user_reload(made):
    reload_focused(made)


@then("窓を閉じると「読み直す」のボタンが選ばれ、画面は契約単価登録のままである")
def _price_reload(made):
    reload_focused(made)
    expect(made.page.get_by_role("heading", name="契約単価登録")).to_be_visible()


@then(parsers.re(r"サーバーが直った後に「読み直す」を選ぶと、登録した(利用者|契約単価)が開く"))
def _opened(made):
    made.repair()
    button(made.page, "読み直す").click()
    made.opened()
    expect(windows(made.page)).to_have_count(0)


@pytest.mark.e2e
def test_登録した利用者を読めないまま_新しく入れ直せる(sign_in):
    """登録は済んでいるので、F2 で捨てるかを聞かずに空の欄へ移り、登録のボタンが戻る。"""
    made = _new_user(sign_in)
    press(made.page, "F9")
    close(made.page)
    press(made.page, "F2")
    expect(field(entry(made.page), "ログイン ID")).to_have_value("")
    expect(windows(made.page)).to_have_count(0)
    expect(button(made.page, made.button).first).to_be_visible()


@pytest.mark.e2e
def test_登録した契約単価を読めないまま_F2_を押すと空の新規になる(sign_in):
    """登録の済んだ値を新しい欄に残さない。残ると、そのまま F9 で同じ中身をもう一度送る。"""
    made = _new_price(sign_in)
    press(made.page, "F9")
    close(made.page)
    press(made.page, "F2")
    area = made.page.get_by_role("region", name="契約単価", exact=True)
    for name in ("医療機関", "商品", "適用開始日", "契約単価"):
        expect(field(area, name)).to_have_value("")
    press(made.page, "F9")
    expect(window(made.page, "エラー")).to_contain_text("入力に誤りがあります")
    assert len(made.server.sent("POST")) == 1


# ---------------------------------------------------------------- 探す・ページ送り
LISTS = {
    "利用者・権限管理": ("SC-22", None, USERS, {**USER, "display_name": "架空 社員", "roles": [], "last_login_at": None}),
    "操作記録照会": ("SC-23", None, r"/api/internal/operation-logs\?", LOG),
    "契約単価登録": ("SC-08", None, PRICES, CONTRACT),
    "マスタ一覧の医療機関": ("SC-21", "医療機関", r"/api/internal/institutions\?", INSTITUTION),
    "マスタ一覧の請求先": ("SC-21", "請求先", r"/api/internal/billing-parties\?", BILLING),
    "マスタ一覧の商品": ("SC-21", "商品", r"/api/internal/products\?", PRODUCT),
    "マスタ一覧の契約単価": ("SC-21", "契約単価", r"/api/internal/contract-prices\?", CONTRACT),
}


def listed(sign_in, who, screen, answer=None):
    number, tab_name, api, row = LISTS[screen]
    page, server = enter(sign_in, who, route(number), lambda server: server.on("GET", api, answer or page_of([row])))
    if tab_name:
        open_tab(page, tab_name)
    if screen == "契約単価登録":
        press(page, "F3")
    expect(listing(page).first).to_be_visible()
    return types.SimpleNamespace(page=page, server=server, api=api, row=row)


@given(parsers.re(r"(?P<who>.+?)が(?P<screen>\S+)の一覧を出していて、サーバーが一覧を返せなくなっている"), target_fixture="at")
def _listed(sign_in, who, screen):
    at = listed(sign_in, who, screen)
    at.server.on("GET", at.api, BROKEN)
    return at


@when("その人が F3 を押し、エラーの窓を閉じる")
def _search(at):
    press(at.page, "F3")
    close(at.page)


@then(parsers.re(r"一覧の場所に「(?P<text>.+)」と出て、0 件とは出ていない"))
def _not_none(at, text):
    assert text == UNREAD
    expect(at.page.get_by_role("status").filter(has_text=text)).to_be_visible()
    expect(at.page.get_by_text(NONE)).to_have_count(0)


@then("サーバーが直った後に F3 を押すと、一覧の行が戻る")
def _rows_back(at):
    at.server.on("GET", at.api, page_of([at.row]))
    press(at.page, "F3")
    expect(listing(at.page).first).to_be_visible()
    expect(at.page.get_by_text(UNREAD)).to_have_count(0)


@pytest.mark.e2e
def test_ページ送りが失敗しても_今のページが残り_もう一度送れる(sign_in):
    def pages(request):
        at, size = (int(re.search(rf"\b{name}=(\d+)", request.url)[1]) for name in ("page", "size"))
        first = (at - 1) * size + 1
        return 200, {"items": [{**LOG, "log_no": n, "target_key": f"K{n:03}"} for n in range(first, min(first + size, 101))],
                     "total": 100, "page": at, "size": size}

    at = listed(sign_in, "情報システム部", "操作記録照会", pages)
    at.server.on("GET", at.api, BROKEN)
    button(at.page, "次へ").click()
    close(at.page)
    expect(listing(at.page).first).to_contain_text("K001")
    expect(at.page.get_by_text(re.compile(r"^1 / \d+ページ$"))).to_be_visible()
    at.server.on("GET", at.api, pages)
    button(at.page, "次へ").click()
    expect(at.page.get_by_text(re.compile(r"^2 / \d+ページ$"))).to_be_visible()
    expect(listing(at.page).first).not_to_contain_text("K001")


@pytest.mark.e2e
def test_0件のときは_今までどおり0件と出る(sign_in):
    at = listed(sign_in, "情報システム部", "操作記録照会")
    at.server.on("GET", at.api, page_of([]))
    press(at.page, "F3")
    expect(at.page.get_by_text(NONE)).to_be_visible()
    expect(at.page.get_by_text(UNREAD)).to_have_count(0)
