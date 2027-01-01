"""結合テストの型に無い保存の操作を、画面から本物の API まで 1 回通す（余分な項目を送って 400 になる誤りを止める）。

仕様は specs/design/sales/screens/SC-06.yaml の「納品先を変更のボタン（営業事務）」（API-043・FN-032・MSG-C14）。
"""
from __future__ import annotations

from playwright.sync_api import expect

from master_e2e import (browser, close_window, field, fill, make_user, message, new_api, new_page, open_tab, panel, playwright,
                        pressed, q, row, setup)
from test_master_it16_institution import jimu, open_institution


def test_SC06_納品先を変更(setup, new_page):
    clerk = jimu(setup)
    institution = setup.institution()
    setup.destination(institution, 1)
    code = f"{institution}-01"
    page = open_institution(new_page, clerk, institution)
    open_tab(page, "納品先")
    panel(page, "納品先").get_by_role("row").filter(has_text=code).click()
    fill(page, "納品先の住所", "架空の住所 2")
    assert pressed(page, "納品先を変更", "PUT") in ((200, None), (204, None))
    shown, actual = message(page, "納品先を変更しました")
    assert shown, actual
    close_window(page)
    expect(field(page, "納品先の住所")).to_have_value("架空の住所 2")
    assert row(f"SELECT address, version FROM delivery_destination WHERE destination_code = {q(code)}") == ["架空の住所 2", "2"]
