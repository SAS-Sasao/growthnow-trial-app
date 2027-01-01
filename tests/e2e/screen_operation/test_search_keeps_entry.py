"""入力のある間に一覧を読めなくても、入力は残る（SC-08・SC-22。DC-250）。"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, then, when

from e2e_screen_operation_kit import button, field, search_area, window
from test_tab_input_kept import BROKEN, bind, enter

LIST = r"/api/internal/contract-prices\?"


@bind("初めて探したのが失敗しても、入力中の契約単価は残る")
def test_初めて探して失敗しても残る():
    pass


def price(page):
    return field(page.get_by_role("region", name="契約単価", exact=True), "契約単価")


@given("営業事務が契約単価登録で新しい契約単価の金額を入れ、一覧をまだ出していない")
def _typing(sign_in, work):
    enter(sign_in, "営業事務", "/sc-08", lambda server: server.on("GET", LIST, BROKEN))
    price(work.page).fill("1234")


@when("営業事務が探し、サーバーが失敗を返す")
def _search_broken(work):
    button(search_area(work.page), "探す").last.click()


@then("エラーの窓が出て、入れた金額は残っている")
def _kept(work):
    expect(window(work.page, "エラー")).to_contain_text("システムの中で誤りが起きました")
    expect(price(work.page)).to_have_value("1,234.00")


@pytest.mark.e2e
def test_画面を開いたときの一覧の失敗でも_入力があれば窓で出す(sign_in):
    """一覧の返事より先に入れ始めた値を、後から来た失敗で消さない（SC-22）。"""
    page, server = enter(sign_in, "情報システム部", "/help", lambda server: server.on("GET", r"/api/internal/users\?", BROKEN))
    server.hold = {"GET"}
    page.evaluate("history.pushState(null, '', '/users'); dispatchEvent(new PopStateEvent('popstate'))")
    name = field(page.get_by_role("region", name=re.compile("利用者$")).first, "ログイン ID")
    name.fill("kakuu-01")
    server.release("GET")
    expect(window(page, "エラー")).to_be_visible()
    expect(name).to_have_value("kakuu-01")
