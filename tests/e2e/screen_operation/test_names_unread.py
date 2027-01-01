"""社員の一覧を読めなかったとき、氏名の所に「氏名不明」と出し、まだ居ない（承認前の「－」）のと分ける（SC-06・SC-08・SC-21。DC-257）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import LOGINS, URLS
from test_names_not_ids import BROKEN, STAFF, USER_ID
from test_return_to_row import install, rows_of, table_rows
from test_tab_input_kept import INSTITUTION, Server, enter, open_tab, panel

UNNAMED = "氏名不明"
NAME = "架空 社員"
ONE = "/sc-08?institution=K001&product=P0000001&from=2027-04-01"
EMPLOYEES = r"/api/internal/codes/employees$"


def open_prices(sign_in, path, staff):
    """承認した行と、承認の前の行が 1 つずつある組。"""
    row = {**rows_of("契約単価")[0], "entered_by": USER_ID}
    rows = [{**row, "approval_status": "承認", "approved_by": USER_ID},
            {**row, "valid_from": "2027-10-01", "approval_status": "入力", "approved_by": None}]
    page = sign_in(LOGINS["営業事務"], "SC-14")
    server = Server(page)
    install(server, "契約単価", rows)
    server.on("GET", EMPLOYEES, staff)
    page.goto(URLS["internal"] + path)
    if path == "/sc-21":
        page.get_by_role("tab", name="契約単価", exact=True).click()
    expect(table_rows(page)).to_have_count(2)
    return page


def history(page):
    return page.get_by_role("table", name="同じ組の履歴", exact=True)


def approvers(page):
    """同じ組の履歴の、承認状態ごとの承認者。"""
    lines = history(page).locator("tbody tr")
    expect(lines).to_have_count(2)
    return {"承認" if "承認" in cells[2] else "入力": cells[3] for cells in lines.evaluate_all("all => all.map(r => [...r.cells].map(c => c.innerText.trim()))")}


@pytest.mark.e2e
@pytest.mark.parametrize("staff,approver", [(BROKEN, UNNAMED), (STAFF, NAME)])
def test_承認者の氏名を引けないときは_承認の前と見分けられる(sign_in, staff, approver):
    page = open_prices(sign_in, ONE, staff)
    expect(history(page).get_by_role("cell", name=approver)).to_have_count(1)
    assert approvers(page) == {"承認": approver, "入力": "－"}
    assert USER_ID not in page.content()


@pytest.mark.e2e
@pytest.mark.parametrize("width", [1366, 1280])
@pytest.mark.parametrize("path", ["/sc-21", ONE])
def test_入力者の氏名を引けないとき(sign_in, work, path, width):
    work.size = {"width": width, "height": 633}
    page = open_prices(sign_in, path, BROKEN)
    expect(table_rows(page).first.locator("td").last).to_have_text(UNNAMED)
    assert USER_ID not in page.content()
    page.evaluate("document.fonts.ready")
    cells = page.get_by_role("cell", name=UNNAMED, exact=True)
    assert cells.evaluate_all("all => all.length > 0 && all.every(c => c.scrollWidth <= c.clientWidth)")      # 列の幅で省かれない


@pytest.mark.e2e
def test_読み込みの間は_不明とは言わない(sign_in):
    page = open_prices(sign_in, ONE, STAFF)
    page.route("**/api/internal/codes/employees", lambda _: None)          # 応えないままにする
    page.reload()
    expect(table_rows(page)).to_have_count(2)
    assert approvers(page) == {"承認": "", "入力": "－"}
    assert UNNAMED not in page.content() and USER_ID not in page.content()


@pytest.mark.e2e
@pytest.mark.parametrize("who,name,label", [("営業事務", "与信限度", "設定者"), ("営業事務", "販売許可", "確認者")])
def test_設定者と確認者の氏名を引けないとき(sign_in, who, name, label):
    license_ = {"license_type_code": "K1", "valid_from": "2026-01-01", "valid_to": "2030-12-31", "license_no": "K-1", "verified_on": "2026-01-05",
                "verified_by": USER_ID, "version": 1}
    shown = {**INSTITUTION, "licenses": [license_], "credit_limit": {"credit_limit": 1000, "set_on": "2026-01-05", "set_by": USER_ID, "version": 1}}

    def given(server):
        server.on("GET", r"/api/internal/institutions/H0001$", (200, shown))
        server.on("GET", EMPLOYEES, BROKEN)

    page, _ = enter(sign_in, who, "/sc-06?code=H0001", given)
    open_tab(page, name)
    area = panel(page, name)
    if name == "販売許可":
        area.locator("tbody tr").first.click()
    expect(area.get_by_text(UNNAMED, exact=True)).to_be_visible()
    expect(area).to_contain_text(label)
    assert USER_ID not in page.content()
