"""タブのある登録の画面の、戻るときの窓の対象と、同じ名前の欄の誤り（商品マスタ登録・医療機関マスタ登録）。"""
from __future__ import annotations

import re

from playwright.sync_api import expect
from pytest_bdd import given, then, when

from e2e_screen_operation_kit import button, field, press, window, windows
from test_tab_input_kept import CASES, bind, edit_both, enter, open_tab, panel

TOLD = "住所は架空の理由で使えません"


@bind("商品マスタ登録でも、戻るときの窓に入力の残るタブの名前が出る")
def test_窓の対象にタブの名前が出る():
    pass


@bind("納品先の欄を直しても、基本のタブの同じ名前の欄の誤りは残る")
def test_同じ名前の欄の誤りは残る():
    pass


@given("商品部が商品マスタ登録の「商品」と「標準単価の履歴」のタブに入力を残している")
def _two(sign_in):
    edit_both(sign_in, "本社の商品部", "商品マスタ登録", "商品", "標準単価の履歴")


@when("商品部が一覧へ戻る")
def _back(work):
    button(work.page, "一覧へ戻る").click()


@then("確認の窓の対象に「商品」と「標準単価の履歴」が並んでいる")
def _targets(work):
    expect(window(work.page, "確認")).to_contain_text(re.compile("商品・標準単価の履歴"))


@given("営業事務が医療機関を変更し、サーバーが「基本」のタブの住所の誤りを返している")
def _refused(sign_in):
    case = CASES["医療機関マスタ登録"]()
    page, server = enter(sign_in, "営業事務", case.path, case.install)
    server.on("PUT", case.api + "$", (400, {"code": "VALIDATION_ERROR", "errors": [{"field": "address", "message": TOLD}]}))
    case.edit(page, "基本")
    press(page, "F9")
    expect(window(page, "エラー")).to_contain_text(TOLD)
    button(windows(page), "閉じる").click()


@when("営業事務が「納品先」のタブで納品先の住所を直す")
def _other_address(work):
    open_tab(work.page, "納品先")
    field(panel(work.page, "納品先"), "納品先の住所").fill("直した納品先")


@then("「基本」のタブの住所の欄の下に、サーバーの返した誤りが残っている")
def _error_left(work):
    open_tab(work.page, "基本")
    expect(field(panel(work.page, "基本"), "住所")).to_have_accessible_description(re.compile(TOLD))
