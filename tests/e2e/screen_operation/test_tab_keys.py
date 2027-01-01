"""タブを切り替えるキー F7・F8（PA-27。DC-262）のシナリオ 4 本と、ブラウザの動きを止めること・携帯の幅・続けて押したときの確かめ。

開く 1 件の応答はここで決める（新しく入れる画面と、タブの有る・無しは、応答に頼らない）。
"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import bottom_bar, key_button, press, windows
from test_bars_and_keys import _open_users
from test_tab_input_kept import INSTITUTION, PRODUCT, Calendar, enter, open_tab, panel, tab
from test_tabs import _editing, _kept, _opened, _typing

FEATURE = "sales/screen_operation.feature"
PATHS = {
    "マスタ一覧": "/sc-21",
    "登録してある物の医療機関マスタ登録": "/sc-06?code=H0001",
    "新しく入れる医療機関マスタ登録": "/sc-06",
    "登録してある物の商品マスタ登録": "/sc-07?code=P0000001",
    "新しく入れる商品マスタ登録": "/sc-07",
    "営業日カレンダー登録": Calendar.path,
}


def bind(name):
    return lambda fn: pytest.mark.e2e(scenario(FEATURE, name)(fn))


@bind("F7 で前のタブ、F8 で次のタブへ移る")
def test_前と次のタブへ移る():
    pass


@bind("移る先のタブが無いキーは、使えない見た目で残り、押しても動かない")
def test_移る先の無いキー():
    pass


@bind("F8 でタブを替えても、入力は残り、捨ててよいかを聞かない")
def test_入力は残る():
    pass


@bind("タブの無い画面の帯には、F7 と F8 を出さない")
def test_タブの無い画面には出さない():
    pass


def open_screen(sign_in, who, screen, name):
    def install(server):
        server.on("GET", r"/api/internal/institutions/H0001$", (200, INSTITUTION))
        server.on("GET", r"/api/internal/products/P0000001$", (200, PRODUCT))
        Calendar().install(server)

    page, _ = enter(sign_in, who, PATHS[screen], install)
    open_tab(page, name)
    return page


def expect_opened(page, name):
    """そのタブが開き、タブの名前が選ばれている。"""
    expect(tab(page, name)).to_have_attribute("aria-selected", "true")
    expect(tab(page, name)).to_be_focused()
    expect(panel(page, name)).to_be_visible()
    expect(windows(page)).to_have_count(0)


# ---------------------------------------------------------------- シナリオのステップ
@given(parsers.re(r"(?P<who>\S+?)が、(?P<screen>.+?)で「(?P<name>.+?)」のタブを開いている"))
def _on_tab(sign_in, who, screen, name):
    open_screen(sign_in, who, screen, name).evaluate("document.activeElement.blur()")       # タブの名前を選んだままにしない


@when(parsers.re(r"(?:その人|営業事務)が (?P<key>F\d) を押す"))
def _press(work, key):
    press(work.page, key)


@then(parsers.parse("「{name}」のタブが開き、そのタブの名前が選ばれている"))
def _moved(work, name):
    expect_opened(work.page, name)


@then(parsers.parse("「{name}」のタブが開いたままである"))
def _stays(work, name):
    work.page.wait_for_timeout(200)
    expect(tab(work.page, name)).to_have_attribute("aria-selected", "true")
    expect(panel(work.page, name)).to_be_visible()


@then(parsers.parse("下の帯の {key} は使えない見た目である"))
def _off(work, key):
    off = key_button(work.page, key)
    expect(off).to_be_disabled()
    expect(off.locator("kbd")).to_have_css("border-style", "dashed")


given("営業事務が「病院 A」を医療機関マスタ登録で開き、「基本」のタブで電話番号を直している")(_editing)
then(parsers.parse("確認の窓は出ずに「{name}」のタブが開く"))(_opened)
then(parsers.parse("「{name}」のタブの名前の後に「入力中」と出る"))(_typing)
then("「基本」のタブに戻ると、直した電話番号が残っている")(_kept)
when("情報システム部が利用者・権限管理の画面を開く")(_open_users)


@then("下の帯に F7 と F8 は出ない")
def _no_tab_keys(work):
    assert bottom_bar(work.page).locator("kbd").all_inner_texts() == ["Esc", "F1", "F2", "F3", "F4", "F9"]


# ---------------------------------------------------------------- シナリオに書いていない決まり（PA-01・PA-27）
@pytest.mark.e2e
def test_帯の並びと名前(sign_in):
    page = open_screen(sign_in, "営業事務", "マスタ一覧", "請求先")
    assert bottom_bar(page).locator("kbd").all_inner_texts() == ["Esc", "F1", "F2", "F3", "F4", "F7", "F8", "F9"]
    for key, name in (("F7", "前のタブ"), ("F8", "次のタブ")):
        expect(key_button(page, key)).to_have_accessible_name(name)
        expect(key_button(page, key)).to_have_text(key + name)


@pytest.mark.e2e
def test_欄を選んでいても移り_次のTabで区画の中へ進む(sign_in):
    page = open_screen(sign_in, "営業事務", "マスタ一覧", "医療機関")
    panel(page, "医療機関").locator("input").first.focus()
    press(page, "F8")
    expect_opened(page, "請求先")
    press(page, "Tab")
    assert panel(page, "請求先").evaluate("e => e !== document.activeElement && e.contains(document.activeElement)")


@pytest.mark.e2e
def test_帯のボタンを押しても移る(sign_in):
    page = open_screen(sign_in, "営業事務", "マスタ一覧", "請求先")
    key_button(page, "F8").click()
    expect_opened(page, "商品")
    key_button(page, "F7").click()
    expect_opened(page, "請求先")


@pytest.mark.e2e
@pytest.mark.parametrize("name", ["医療機関", "請求先", "契約単価"])
def test_移る先が有っても無くても_ブラウザの動きを止める(sign_in, name):
    page = open_screen(sign_in, "営業事務", "マスタ一覧", name)
    page.evaluate("() => { window.stopped = []; addEventListener('keydown', e => window.stopped.push([e.key, e.defaultPrevented])) }")
    press(page, "F7")
    press(page, "F8")
    assert page.evaluate("window.stopped") == [["F7", True], ["F8", True]]


@pytest.mark.e2e
def test_押したままでも_1_つだけ移る(sign_in):
    page = open_screen(sign_in, "営業事務", "マスタ一覧", "医療機関")
    for _ in range(3):
        page.keyboard.down("F8")
    page.keyboard.up("F8")
    expect_opened(page, "請求先")


@pytest.mark.e2e
def test_携帯の幅では_キーの帯を出さず_F8で移らない(sign_in, work):
    work.size = {"width": 390, "height": 844}
    page = open_screen(sign_in, "営業事務", "マスタ一覧", "医療機関")
    expect(page.locator("kbd")).to_have_count(0)
    press(page, "F8")
    _stays(work, "医療機関")


@pytest.mark.e2e
@pytest.mark.parametrize("width", [1366, 1278])
@pytest.mark.parametrize("who,screen,name", [
    ("営業事務", "マスタ一覧", "契約単価"), ("営業事務", "登録してある物の医療機関マスタ登録", "納品先"),
    ("本社の商品部", "登録してある物の商品マスタ登録", "標準単価の履歴"), ("情報システム部", "営業日カレンダー登録", "営業日カレンダー"),
])
def test_ボタンが増えても_下の帯は_1_行に収まる(sign_in, work, width, who, screen, name):
    work.size = {"width": width, "height": 633}
    page = open_screen(sign_in, who, screen, name)
    tops = bottom_bar(page).locator("button").evaluate_all("all => all.map(b => Math.round(b.getBoundingClientRect().top))")
    assert len(tops) >= 8 and len(set(tops)) == 1, tops
