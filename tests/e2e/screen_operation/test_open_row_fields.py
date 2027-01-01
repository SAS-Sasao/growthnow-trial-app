"""一覧の行を選んで別の 1 件を読む間も、登録の欄は直せない（読み終わると中身が替わり、入れた値が消えるため。DC-250）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import entry, field, rows
from test_tab_input_kept import enter, page_of
from test_working_fields import CONTRACT, USER, User, locked


@pytest.mark.e2e
def test_利用者を選んで読む間は_登録の欄を直せない(sign_in):
    case = User("/users", r"/api/internal/users/U0000009", USER, {}, {})
    page, server = enter(sign_in, "情報システム部", case.path, case.install)
    server.hold = {"GET"}
    rows(page).first.click()
    name = field(entry(page), "ログイン ID")
    name.focus()
    page.keyboard.type("kesareru")
    assert locked(name)
    expect(name).to_have_value("")
    server.release("GET")
    expect(entry(page)).to_contain_text("e9@example.invalid")
    assert not locked(field(entry(page), "氏名"))


@pytest.mark.e2e
def test_契約単価を選んで読む間は_登録の欄を直せない(sign_in):
    first, second = CONTRACT, {**CONTRACT, "valid_from": "2027-10-01", "contract_price": 800}
    page, server = enter(sign_in, "営業事務", "/sc-08?institution=H0001&product=P0000001&from=2027-04-01",
                         lambda server: server.on("GET", r"/api/internal/contract-prices\?", lambda _: page_of([first, second])))
    server.hold = {"GET"}
    page.get_by_role("region", name="一覧", exact=True).locator("tbody tr").nth(1).click()
    price = field(page.get_by_role("region", name="契約単価", exact=True), "契約単価")
    price.focus()
    page.keyboard.press("End")
    page.keyboard.type("9")
    assert locked(price)
    server.release("GET")
    expect(price).to_have_value("800.00")
    assert not locked(price)
