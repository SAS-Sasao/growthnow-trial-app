"""小数 2 桁の単価を入れる欄（標準単価・契約単価）の 3 桁ごとのカンマ（PA-15。DC-263）。応答はここで決める。"""
from __future__ import annotations

import types

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import button, field, press, window, windows
from test_tab_input_kept import INSTITUTION, PRODUCT, enter, open_tab, page_of, panel
from test_working_fields import CONTRACT

FEATURE = "sales/screen_operation.feature"


def bind(name):
    return lambda fn: pytest.mark.e2e(scenario(FEATURE, name)(fn))


@bind("単価は、欄を離れると 3 桁ごとのカンマと小数 2 桁で出て、欄に入ると入れた数字だけになる")
def test_離れるとそろえ_入ると入れた数字だけ():
    pass


@bind("契約単価は、カンマ付きでも全角でも入れられ、数字だけで送る")
def test_カンマ付きと全角を受ける():
    pass


@bind("読めない契約単価と小数の桁が多い契約単価は、丸めずに誤りにする")
def test_丸めずに誤りにする():
    pass


def contract_box(page):
    return field(page.get_by_role("region", name="契約単価", exact=True), "契約単価")


def product_price(sign_in, who):
    def install(server):
        server.on("GET", r"/api/internal/products/P0000001$", (200, PRODUCT))
        server.on("POST", r"/standard-prices$", (200, {}))

    page, server = enter(sign_in, who, "/sc-07?code=P0000001", install)
    open_tab(page, "標準単価の履歴")
    return types.SimpleNamespace(page=page, server=server, box=field(panel(page, "標準単価の履歴"), "標準単価"))


def new_contract(sign_in, who):
    def install(server):
        server.on("GET", r"/api/internal/institutions\?", page_of([INSTITUTION]))
        server.on("GET", r"/api/internal/products\?", page_of([PRODUCT]))
        server.on("GET", r"/api/internal/contract-prices\?", page_of([CONTRACT]))
        server.on("POST", r"/api/internal/contract-prices$", (200, {}))

    page, server = enter(sign_in, who, "/sc-08", install)
    return types.SimpleNamespace(page=page, server=server, box=contract_box(page))


OPEN = {"商品マスタ登録": product_price, "契約単価登録": new_contract}


def type_in(price, text):
    """1 字ずつ打つ。打った字は、欄にいる間はそのまま残る。"""
    price.box.focus()
    price.page.keyboard.press("Control+A")
    price.page.keyboard.type(text)
    expect(price.box).to_have_value(text)


# ---------------------------------------------------------------- シナリオのステップ
@given(parsers.re(r"(?P<who>\S+?)が(?P<screen>商品マスタ登録|契約単価登録)で(?:標準単価|契約単価)を入れられる"), target_fixture="price")
def _open(sign_in, who, screen):
    return OPEN[screen](sign_in, who)


@when(parsers.re(r"その人が(?:標準単価|契約単価)に「(?P<text>.+)」を入れて、欄を離れる"))
def _leave(price, text):
    type_in(price, text)
    press(price.page, "Tab")
    expect(price.box).not_to_be_focused()


@then(parsers.re(r"(?:標準単価|契約単価)の欄は「(?P<shown>.+)」と出る"))
def _shown(price, shown):
    expect(price.box).to_have_value(shown)
    expect(price.box).not_to_have_attribute("aria-invalid", "true")


@then(parsers.re(r"もう一度欄に入ると「(?P<raw>.+)」と出る"))
def _again(price, raw):
    press(price.page, "Shift+Tab")
    expect(price.box).to_be_focused()
    expect(price.box).to_have_value(raw)


def filled_contract(sign_in):
    price = new_contract(sign_in, "営業事務")
    area = price.page.get_by_role("region", name="契約単価", exact=True)
    for name, code in (("医療機関", "H0001"), ("商品", "P0000001")):
        field(area, name).fill(code)
        press(price.page, "Tab")
    field(area, "適用開始日").fill("2027-04-01")
    price.page.wait_for_load_state("networkidle")
    return price


@given("営業事務が新しい契約単価の、単価のほかの必要な欄を全部入れている", target_fixture="price")
def _filled(sign_in):
    return filled_contract(sign_in)


@when(parsers.re(r"営業事務が契約単価に「(?P<text>.+)」を入れて F9 を押す"))
def _save(price, text):
    type_in(price, text)
    press(price.page, "F9")


def expect_sent(price, method, amount):
    expect(window(price.page, "完了")).to_be_visible()
    assert [body["contract_price"] for _, _, body in price.server.sent(method)] == [amount]


@then(parsers.re(r"契約単価は (?P<sent>[\d.]+) で送られ、完了の窓が出る"))
def _sent(price, sent):
    expect_sent(price, "POST", float(sent))


@then("登録は送られず、契約単価の欄に誤りが出る")
def _refused(price):
    expect(window(price.page, "エラー")).to_be_visible()
    expect(price.box).to_have_attribute("aria-invalid", "true")
    assert price.server.sent("POST") == []


# ---------------------------------------------------------------- シナリオに書いていない決まり（PA-15）
@pytest.mark.e2e
@pytest.mark.parametrize("text", ["1,", "1234.", "1,234."])
def test_打っている途中は誤りにせず_そのまま離れたら誤りにする(sign_in, text):
    price = new_contract(sign_in, "営業事務")
    type_in(price, text)
    expect(price.box).not_to_have_attribute("aria-invalid", "true")
    press(price.page, "Tab")
    expect(price.box).to_have_value(text)
    expect(price.box).to_have_attribute("aria-invalid", "true")


@pytest.mark.e2e
@pytest.mark.parametrize("text", ["1,23.5", "1234.567"])
def test_読めない値と桁の多い値は_離れても入れたまま(sign_in, text):
    price = product_price(sign_in, "本社の商品部")
    type_in(price, text)
    press(price.page, "Tab")
    expect(price.box).to_have_value(text)
    expect(price.box).to_have_attribute("aria-invalid", "true")


@pytest.mark.e2e
def test_標準単価も数字だけで送る(sign_in):
    price = product_price(sign_in, "本社の商品部")
    field(panel(price.page, "標準単価の履歴"), "適用開始日").fill("2027-04-01")
    type_in(price, "1,234.5")
    press(price.page, "F9")
    button(windows(price.page), "はい（足す）").click()
    expect(window(price.page, "完了")).to_be_visible()
    assert [body["standard_price"] for _, _, body in price.server.sent("POST")] == [1234.5]


def open_contract(sign_in, amount):
    """登録してある契約単価を開く。"""
    def install(server):
        server.on("GET", r"/api/internal/contract-prices\?", page_of([{**CONTRACT, "contract_price": amount}]))
        server.on("PUT", r"/api/internal/contract-prices/", (200, {}))

    page, server = enter(sign_in, "営業事務", "/sc-08?institution=H0001&product=P0000001&from=2027-04-01", install)
    return types.SimpleNamespace(page=page, server=server, box=contract_box(page))


@pytest.mark.e2e
@pytest.mark.parametrize("amount,shown,inside", [(1200, "1,200.00", "1200"), (1200.5, "1,200.50", "1200.5"), (1234.56, "1,234.56", "1234.56")])
def test_登録してある契約単価も_欄に入ると足した_0_を外し_送る値は変わらない(sign_in, amount, shown, inside):
    price = open_contract(sign_in, amount)
    expect(price.box).to_have_value(shown)
    price.box.focus()
    expect(price.box).to_have_value(inside)
    area = price.page.get_by_role("region", name="契約単価", exact=True)
    field(area, "適用終了日").fill("2028-03-31")
    expect(price.box).to_have_value(shown)
    press(price.page, "F9")
    expect_sent(price, "PUT", amount)


@pytest.mark.e2e
@pytest.mark.parametrize("text,shown,sent", [("1200", "1,200.00", 1200), ("1200.00", "1,200.00", 1200), ("1200.50", "1,200.50", 1200.5)])
def test_入れた_0_は残し_送る値は変わらない(sign_in, text, shown, sent):
    price = filled_contract(sign_in)
    type_in(price, text)
    press(price.page, "Tab")
    expect(price.box).to_have_value(shown)
    press(price.page, "Shift+Tab")
    expect(price.box).to_have_value(text)
    press(price.page, "F9")
    expect_sent(price, "POST", sent)
