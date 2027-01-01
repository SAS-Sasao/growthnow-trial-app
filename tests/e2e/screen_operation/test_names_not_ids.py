"""人の名前を出す所に、内部の識別子（36 桁の利用者 ID）を出さない（SC-08・SC-21・SC-23）。操作記録の対象キーは別（そのまま出す）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import LOGINS, URLS
from test_list_unread import LOG
from test_return_to_row import install, rows_of, table_rows
from test_tab_input_kept import Server, enter, page_of

USER_ID = "b84bafa5-70f8-4263-a745-8641d5c12b68"
TARGET = "3c1f0a52-9f1e-4d0c-8a35-0d3c5b7e9f11"
BROKEN = (500, {"code": "INTERNAL_ERROR"})
STAFF = (200, {"items": [{"code": "S1", "name": "架空 社員", "active": False, "user_id": USER_ID}]})


def contracts():
    return [{**row, "entered_by": USER_ID, "approved_by": USER_ID} for row in rows_of("契約単価")[:3]]


@pytest.mark.e2e
@pytest.mark.parametrize("path", ["/sc-21", "/sc-08?institution=K001&product=P0000001&from=2027-04-01"])
@pytest.mark.parametrize("staff,shown", [(BROKEN, False), (STAFF, True)])
def test_契約単価の入力者と承認者に_識別子を出さない(sign_in, path, staff, shown):
    page = sign_in(LOGINS["営業事務"], "SC-14")
    server = Server(page)
    install(server, "契約単価", contracts())
    server.on("GET", r"/api/internal/codes/employees$", staff)
    page.goto(URLS["internal"] + path)
    if path == "/sc-21":
        page.get_by_role("tab", name="契約単価", exact=True).click()
    expect(table_rows(page).first).to_be_visible()
    page.wait_for_load_state("networkidle")
    text = page.locator("main").inner_text()
    assert USER_ID not in text
    assert ("架空 社員" in text) is shown          # 退職した人も、一覧が読めていれば名前で出す


@pytest.mark.e2e
def test_操作記録の利用者は_氏名が無ければログインIDで出す(sign_in):
    log = {**LOG, "user_id": USER_ID, "display_name": None, "target_key": TARGET}
    page, _ = enter(sign_in, "情報システム部", "/operation-logs", lambda server: server.on("GET", r"/api/internal/operation-logs\?", page_of([log])))
    row = page.locator("tbody tr").first
    expect(row).to_contain_text("e9@example.invalid")
    expect(row).not_to_contain_text(USER_ID)
    expect(row).to_contain_text(TARGET)
