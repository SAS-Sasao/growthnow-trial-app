"""「保存の後の読み直しに失敗しても、ほかのタブの入力は残る」（MSG-C26。DC-250）。"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, then, when

from e2e_screen_operation_kit import button, press, window, windows
from test_tab_input_kept import BROKEN, CASES, bind, edit_both, enter, open_tab

SAVED = {"商品マスタ登録": "商品を変更しました。", "医療機関マスタ登録": "医療機関を変更しました。", "営業日カレンダー登録": "暦を変更しました。"}


@bind("保存の後の読み直しに失敗しても、ほかのタブの入力は残る")
def test_読み直しに失敗しても残る():
    pass


@given(parsers.re(r"(?P<who>.+?)が(?P<screen>\S+登録)で、「(?P<other>.+?)」のタブに入力を残して「(?P<name>.+?)」のタブを直した後に、"
                  r"サーバーから中身を読めなくなった"), target_fixture="opened")
def _unreadable(sign_in, who, screen, other, name):
    opened = edit_both(sign_in, who, screen, name, other)
    opened.screen.unreadable()
    opened.saved = SAVED[screen]
    return opened


@when(parsers.re(r"その人が「(?P<name>.+?)」のタブを保存する"))
def _save(opened, name):
    press(opened.page, "F9")


@then(parsers.re(r"エラーの窓が 1 つだけ出て、保存できたことと「(?P<text>.+)」が書いてある"))
def _told(opened, text):
    shown = window(opened.page, "エラー")
    expect(shown).to_contain_text(opened.saved + text)
    expect(windows(opened.page)).to_have_count(1)
    button(shown, "閉じる").click()
    expect(windows(opened.page)).to_have_count(0)


@then(parsers.re(r"窓を閉じると「読み直す」のボタンが選ばれ、「(?P<name>.+?)」のタブの入力は残っている"))
def _kept(opened, name):
    expect(button(opened.page, "読み直す")).to_be_focused()
    open_tab(opened.page, name)
    opened.screen.expect_edited(opened.page, name)


@pytest.mark.e2e
def test_読み直すが失敗しても_入力とボタンは残る(sign_in):
    """「読み直す」を押した後の読み込みの失敗。入れた値は、最新を読めるまで捨てない。"""
    opened = edit_both(sign_in, "営業事務", "医療機関マスタ登録", "基本", "納品先")
    opened.screen.updated_by_other()
    press(opened.page, "F9")
    button(windows(opened.page), "閉じる").click()
    opened.screen.unreadable()
    button(opened.page, "読み直す").click()
    button(window(opened.page, "エラー"), "閉じる").click()
    expect(button(opened.page, "読み直す")).to_be_visible()
    opened.screen.expect_edited(opened.page, "基本")


@pytest.mark.e2e
def test_画面を開いたときの失敗は_今までどおりエラー案内になる(sign_in):
    case = CASES["商品マスタ登録"]()
    page, _ = enter(sign_in, "本社の商品部", case.path, lambda server: server.on("GET", case.api + "$", BROKEN))
    expect(page.get_by_role("main")).to_contain_text(re.compile("エラー|止まって|誤り"))
    expect(page.get_by_role("tab")).to_have_count(0)
