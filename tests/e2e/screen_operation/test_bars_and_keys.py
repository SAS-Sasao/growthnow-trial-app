"""「上の帯と戻る」の 4 本と「ファンクションキー」の 8 本（順 3）。残りは順 4 と順 6。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import (CONTACT, IT, URLS, bottom_bar, button, control, entry, field, fill_new, key_button,
                                      route, rows, search_area, window, windows)

FEATURE = "sales/screen_operation.feature"


def bind(name):
    return lambda fn: pytest.mark.e2e(scenario(FEATURE, name)(fn))


@bind("戻るは画面の名前の左にある")
def test_戻るは画面の名前の左():
    pass


@bind("入力が残っているときに戻ると、捨ててよいかを聞く")
def test_戻るときに捨ててよいかを聞く():
    pass


@bind("捨てないと答えると、入力の途中へ戻る")
def test_捨てないなら入力の途中へ():
    pass


@bind("捨てると答えると、メニューに戻る")
def test_捨てるならメニューへ():
    pass


@bind("Esc でメニューに戻る")
def test_Escで戻る():
    pass


@bind("F1 でヘルプを開いても、入力が残る")
def test_F1でヘルプ():
    pass


@bind("F3 で今の条件で探す")
def test_F3で探す():
    pass


@bind("F4 で条件をはじめの値に戻す")
def test_F4で条件を消す():
    pass


@bind("F9 と Ctrl+Enter で登録できる")
def test_F9とCtrlEnterで登録():
    pass


@bind("使えないキーは、帯に使えない見た目で残り、押しても何も起きない")
def test_使えないキー():
    pass


@bind("日本語の変換の途中は、キーを画面で受けない")
def test_変換の途中():
    pass


@bind("医療機関向けの画面には、キーの帯を出さない")
def test_医療機関向けはキーの帯なし():
    pass


# ---------------------------------------------------------------- 上の帯と戻る
@when("情報システム部が利用者・権限管理の画面を開く")
def _open_users(users_screen):
    users_screen()


@then("上の帯の画面の名前の左に「メニューに戻る」が出る")
def _back_left(work):
    top = work.page.get_by_role("banner")
    back = control(top, "メニューに戻る")
    expect(back).to_be_visible()
    left, title = back.bounding_box(), top.get_by_role("heading", level=1).bounding_box()
    assert left["x"] + left["width"] <= title["x"], (left, title)


@then("左の縦のメニューは出ない")
def _no_side_menu(work):
    expect(work.page.get_by_role("navigation", name="メニュー")).to_have_count(0)
    expect(button(work.page, "メニューを開く")).to_have_count(0)


@given("情報システム部が利用者・権限管理の画面で氏名を入れている")
def _typed(users_screen):
    field(entry(users_screen()), "氏名").fill("架空 途中")


@when("情報システム部が戻る")
def _go_back(work):
    control(work.page, "メニューに戻る").click()


@given("情報システム部が氏名を入れたまま戻ろうとして、確認の窓が出ている")
def _asked(users_screen, work):
    _typed(users_screen)
    _go_back(work)
    expect(window(work.page, "確認")).to_be_visible()


@then("利用者・権限管理の画面のままである")
def _same_screen(work):
    expect(windows(work.page)).to_have_count(0)
    expect(work.page).to_have_url(URLS["internal"] + route("SC-22"))


@then("入れた氏名が残っている")
def _name_left(work):
    expect(field(entry(work.page), "氏名")).to_have_value("架空 途中")


# ---------------------------------------------------------------- ファンクションキー
@given("情報システム部が利用者・権限管理の画面を開き、何も入れていない")
def _opened(users_screen):
    users_screen()


@given(parsers.parse("情報システム部が利用者・権限管理の画面で、新しい利用者の氏名に「{name}」を入れている"))
def _new_name(users_screen, name):
    field(entry(users_screen()), "氏名").fill(name)


@then("ヘルプ・問合せ窓口の画面が新しいタブで開く")
def _help_tab(work):
    context = work.page.context
    for _ in range(50):
        if len(context.pages) > 1:
            break
        work.page.wait_for_timeout(100)
    assert len(context.pages) == 2, "新しいタブが開かない"
    tab = context.pages[-1]
    expect(tab).to_have_url(URLS["internal"] + route("SC-34"))
    expect(tab.get_by_role("heading", level=1)).to_have_text("ヘルプ・問合せ窓口")


@then(parsers.parse("利用者・権限管理の画面の氏名は「{name}」のままである"))
def _name_kept(work, name):
    expect(work.page).to_have_url(URLS["internal"] + route("SC-22"))
    expect(field(entry(work.page), "氏名")).to_have_value(name)


@given("情報システム部が利用者・権限管理の画面で、氏名の条件に「社員 E3」を入れ、まだ探していない")
def _condition(users_screen, person):
    person("社員 E3")
    field(search_area(users_screen()), "氏名").fill("社員 E3")


@then("一覧に「社員 E3」の 1 件だけが出る")
def _only_e3(work):
    expect(rows(work.page)).to_have_count(1)
    expect(rows(work.page)).to_contain_text("社員 E3")


@given("情報システム部が利用者・権限管理の画面で、氏名の条件に「社員 E3」、利用状態の条件に停止を入れている")
def _conditions(users_screen):
    area = search_area(users_screen())
    field(area, "氏名").fill("社員 E3")
    field(area, "利用状態").select_option("停止")


@then("氏名の条件が空になる")
def _name_cleared(work):
    expect(field(search_area(work.page), "氏名")).to_have_value("")


@then("利用状態の条件が利用中になる")
def _status_default(work):
    expect(field(search_area(work.page), "利用状態")).to_have_value("利用中")


@given("情報システム部が操作記録照会の画面を開いている")
def _logs(sign_in, work):
    page = sign_in(IT, "SC-23")
    expect(page.get_by_role("table").locator("tbody tr").first).to_be_visible()
    page.wait_for_load_state("networkidle")
    work.before = page.get_by_role("main").inner_text()


@then("画面は変わらない")
def _unchanged(work):
    work.page.wait_for_load_state("networkidle")
    expect(work.page).to_have_url(URLS["internal"] + route("SC-23"))
    expect(windows(work.page)).to_have_count(0)
    assert work.page.get_by_role("main").inner_text() == work.before


@then("下の帯の F9 は使えない見た目である")
def _f9_off(work):
    f9 = key_button(work.page, "F9")
    expect(f9).to_be_visible()
    expect(f9).to_be_disabled()
    expect(f9).to_have_css("border-top-style", "dashed")


@given(parsers.re(r"情報システム部が利用者・権限管理の画面で、必要な欄を全部入れ、氏名の欄で日本語を(?P<state>変換している|変換し終えている)"))
def _composing(users_screen, work, state):
    page = users_screen()
    work.made = fill_new(page, name="架空 ")
    target = field(entry(page), "氏名")
    target.focus()
    page.keyboard.press("End")
    ime = page.context.new_cdp_session(page)
    ime.send("Input.imeSetComposition", {"text": "とうろく", "selectionStart": 4, "selectionEnd": 4})
    if state == "変換し終えている":
        ime.send("Input.insertText", {"text": "登録"})


@then(parsers.re(r"完了の窓は(?P<result>出ない|出る)"))
def _result(work, result):
    if result == "出る":
        expect(window(work.page, "完了")).to_be_visible()
        return
    work.page.wait_for_timeout(1000)
    expect(windows(work.page)).to_have_count(0)


@when("医療機関担当者がパソコンでパスワード変更の画面を開く")
def _portal_password(sign_in):
    sign_in(CONTACT, "SC-32", "portal")


@then("下の帯にファンクションキーは出ない")
def _no_keys(work):
    expect(bottom_bar(work.page)).to_be_visible()
    for key in ("F1", "F2", "F3", "F4", "F9"):
        expect(key_button(work.page, key)).to_have_count(0)


@then("下の帯に「パスワードを変更」のボタンが出る")
def _password_button(work):
    expect(button(bottom_bar(work.page), "パスワードを変更")).to_be_visible()
