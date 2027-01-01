"""日付を途中まで入れた欄の扱い。保存する欄と、探す条件の欄（PA-03・PA-15。DC-250）。"""
from __future__ import annotations

import re
import types

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, then, when

from e2e_screen_operation_kit import button, entry, field, press, search_area, window, windows
from test_tab_input_kept import CASES, INSTITUTION, PRODUCT, bind, enter, open_tab, page_of, panel, tab
from test_working_fields import USER, User

ASK = "日付を最後まで入れるか、空にしてください。"


@bind("空にできる日付を途中まで入れたときは、終わりなしで送らずに誤りにする")
def test_途中までの適用終了日は送らない():
    pass


@bind("探す条件の日付が途中までのときは、その条件を外して探さない")
def test_途中までの条件では探さない():
    pass


def type_year(box):
    """日付の欄の年だけを打つ。"""
    box.fill("")
    box.focus()
    box.page.keyboard.type("2027")


def half(box):
    return box.evaluate("e => e.validity.badInput")


def under(box):
    """欄が指す誤りの文。"""
    return box.evaluate("e => (e.getAttribute('aria-describedby') || '').split(/\\s+/)"
                        ".map(i => document.getElementById(i)).filter(e => e?.matches('[data-field-error]')).map(e => e.innerText).join(' ')")


def conditions(server):
    """探した条件。1 ページの件数は、誤りの行が出て一覧の高さが変わっても替わるので、数えない（PA-02）。"""
    return {re.sub(r"&?\b(page|size)=\d+", "", url) for _, url, _ in server.calls}


# ---------------------------------------------------------------- 保存する欄
def half_price(sign_in, who):
    """標準単価を足すタブ。"""
    case = CASES["商品マスタ登録"]()
    page, server = enter(sign_in, who, case.path, case.install)
    server.on("POST", r"/standard-prices$", (200, {}))
    open_tab(page, "標準単価の履歴")
    return page, server, panel(page, "標準単価の履歴"), "標準単価"


def half_contract(sign_in, who):
    def install(server):
        server.on("GET", r"/api/internal/institutions\?", page_of([INSTITUTION]))
        server.on("GET", r"/api/internal/products\?", page_of([PRODUCT]))
        server.on("POST", r"/api/internal/contract-prices$", (200, {}))

    page, server = enter(sign_in, who, "/sc-08", install)
    area = page.get_by_role("region", name="契約単価", exact=True)
    for name, code in (("医療機関", "H0001"), ("商品", "P0000001")):
        field(area, name).fill(code)
        field(area, name).press("Tab")
    page.wait_for_load_state("networkidle")
    return page, server, area, "契約単価"


@given(parsers.re(r"(?P<who>.+?)が(?P<screen>\S+)で、適用終了日の年だけを入れ、ほかの必要な欄を全部入れている"), target_fixture="half_done")
def _half(sign_in, who, screen):
    page, server, area, price = (half_price if screen == "商品マスタ登録" else half_contract)(sign_in, who)
    field(area, "適用開始日").fill("2027-04-01")
    field(area, price).fill("1200")
    type_year(field(area, "適用終了日"))
    return types.SimpleNamespace(page=page, server=server, box=field(area, "適用終了日"))


@when(parsers.re(r"その人が (?P<key>F\d) を押す"))
def _press(half_done, key):
    half_done.before = conditions(half_done.server)
    press(half_done.page, key)


@then(parsers.re(r"エラーの窓に「(?P<name>.+?)」と「(?P<text>.+?)」が並び、何も送られていない"))
def _told(half_done, name, text):
    expect(window(half_done.page, "エラー").get_by_role("listitem")).to_have_text([re.compile(f"{name}.*{text}")])
    assert half_done.server.sent("POST", "PUT") == []


@then("窓を閉じると、適用終了日の欄が選ばれ、入れた年が残っている")
def _focused(half_done):
    button(windows(half_done.page), "閉じる").click()
    expect(half_done.box).to_be_focused()
    assert half(half_done.box)


def stopped(page, _):
    field(panel(page, "基本"), "取引状態").select_option("取引停止")
    return field(panel(page, "基本"), "取引停止日")


def license_of(name):
    def find(page, _):
        open_tab(page, "販売許可")
        return field(panel(page, "販売許可"), name)
    return find


def consented(page, _):
    open_tab(page, "90 日未満の了承")
    return field(panel(page, "90 日未満の了承"), "了承日")


def discontinued(page, _):
    field(panel(page, "商品"), "販売状態").select_option("販売終了")
    return field(panel(page, "商品"), "販売終了日")


def retired(page, case):
    case.ready(page)
    field(entry(page), "在籍状態").select_option("退職")
    return field(entry(page), "退職日")


def user():
    return User("/users", r"/api/internal/users/U0000009", USER, {}, {})


@pytest.mark.e2e
@pytest.mark.parametrize(("who", "make", "find"), [
    ("営業事務", CASES["医療機関マスタ登録"], stopped),
    ("品質保証・薬事", CASES["医療機関マスタ登録"], license_of("有効開始日")),
    ("品質保証・薬事", CASES["医療機関マスタ登録"], license_of("有効期限")),
    ("品質保証・薬事", CASES["医療機関マスタ登録"], license_of("確認日")),
    ("営業事務", CASES["医療機関マスタ登録"], consented),
    ("本社の商品部", CASES["商品マスタ登録"], discontinued),
    ("情報システム部", user, retired),
], ids=["取引停止日", "有効開始日", "有効期限", "確認日", "了承日", "販売終了日", "退職日"])
def test_必須の日付も_途中までなら送らずに同じ文を出す(sign_in, who, make, find):
    case = make()
    page, server = enter(sign_in, who, case.path, case.install)
    box = find(page, case)
    type_year(box)
    assert half(box)
    press(page, "F9")
    expect(window(page, "エラー")).to_contain_text(ASK)
    assert server.sent("POST", "PUT") == []
    button(windows(page), "閉じる").click()
    assert ASK in under(box) and half(box)


@pytest.mark.e2e
def test_途中までの日付も_入力が残っていると数え_直すと誤りが消える(sign_in):
    page, _, area, _ = half_price(sign_in, "本社の商品部")
    box = field(area, "適用終了日")
    type_year(box)
    box.press("Shift+Tab")
    page.keyboard.press("Shift+Tab")
    assert ASK in under(box)
    expect(tab(page, "標準単価の履歴")).to_contain_text("入力中")
    box.fill("2027-04-30")
    assert under(box) == ""


@pytest.mark.e2e
def test_途中までの停止日では_利用者を止められない(sign_in):
    case = user()
    page, _ = enter(sign_in, "情報システム部", case.path, case.install)
    case.ready(page)
    type_year(field(entry(page), "停止日"))
    expect(button(page, "利用者を止める")).to_be_disabled()


# ---------------------------------------------------------------- 探す条件
def contract_range(page):
    button(search_area(page), "ほかの条件").click()
    return search_area(page).get_by_label(re.compile("^適用開始日 から"))


def master_day(page):
    open_tab(page, "契約単価")
    page.wait_for_load_state("networkidle")
    return field(search_area(page), "適用日")


def login_range(page):
    button(search_area(page), "ほかの条件").click()
    return search_area(page).get_by_label(re.compile("^最終ログイン日時 から"))


CONDITIONS = {"契約単価登録": ("/sc-08", contract_range), "マスタ一覧": ("/sc-21", master_day), "利用者・権限管理": ("/users", login_range)}


@given(parsers.re(r"(?P<who>.+?)が(?P<screen>\S+)で、(?P<name>\S+)を年だけ入れている"), target_fixture="half_done")
def _condition(sign_in, who, screen, name):
    path, find = CONDITIONS[screen]
    page, server = enter(sign_in, who, path, lambda server: server.on("GET", r"/(contract-prices|users)\?", page_of([])))
    box = find(page)
    page.wait_for_timeout(300)      # 「ほかの条件」を開くと一覧の高さが変わり、探し直すことがある
    type_year(box)
    return types.SimpleNamespace(page=page, server=server, box=box)


@then(parsers.re(r"探さずに、.+の欄の下に「(?P<text>.+?)」と出て、その欄が選ばれている"))
def _not_searched(half_done, text):
    expect(half_done.box).to_be_focused()
    expect(search_area(half_done.page)).to_contain_text(text)
    assert text in under(half_done.box)
    half_done.page.wait_for_timeout(300)
    assert conditions(half_done.server) == half_done.before
    assert half(half_done.box)


@then("F4 を押すと、途中まで入れた日付も消える")
def _cleared(half_done):
    press(half_done.page, "F4")
    expect(search_area(half_done.page)).not_to_contain_text(ASK)
    assert not half(half_done.box)
