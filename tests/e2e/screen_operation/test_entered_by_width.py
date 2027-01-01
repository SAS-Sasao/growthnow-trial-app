"""契約単価の一覧の入力者の列の幅（SC-08・SC-21。DC-264）。行の中身は、どの列も一番長い見本にして、応答をここで決める。"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import button, search_area
from test_return_to_row import install, rows_of, table_rows
from test_tab_input_kept import enter, open_tab

PATHS = {"マスタ一覧": "/sc-21", "契約単価登録": "/sc-08"}
LONGEST = {"institution_name": "架空総合病院東館別棟", "product_name": "架空の注射針 10 型 長", "valid_from": "2026-12-31", "valid_to": "2027-12-31",
           "contract_price": 9999999999.99, "approval_status": "差し戻し", "entered_by": "U9"}
# 文字の端が、列の中（余白の内側）に収まっているか
WHOLE = """all => all.every(c => { const r = document.createRange(); r.selectNodeContents(c);
    const s = getComputedStyle(c); return r.getBoundingClientRect().right <= c.getBoundingClientRect().right - parseFloat(s.paddingRight) + 0.01 })"""


@pytest.mark.e2e
@scenario("sales/screen_operation.feature", "契約単価の一覧の入力者は、姓と名が 4 文字ずつの氏名まで省かれない")
def test_入力者は省かれない():
    pass


@given(parsers.parse("氏名が「{name}」の社員が入れた契約単価がある"), target_fixture="prepare")
def _entered(name):
    def prepare(server):
        install(server, "契約単価", [{**row, **LONGEST} for row in rows_of("契約単価")[:3]])
        server.on("GET", r"/api/internal/codes/employees$", (200, {"items": [{"code": "S9", "name": name, "active": True, "user_id": "U9"}]}))

    return prepare


@when(parsers.re(r"(?P<who>\S+?)が(?P<screen>マスタ一覧|契約単価登録)で契約単価を探す"))
def _search(sign_in, prepare, who, screen):
    page, _ = enter(sign_in, who, PATHS[screen], prepare)
    if screen == "マスタ一覧":
        open_tab(page, "契約単価")
    button(search_area(page), "探す").click()
    expect(table_rows(page)).to_have_count(3)
    page.evaluate("document.fonts.ready")


@then(parsers.parse("一覧の入力者に「{name}」が、末尾を省かれずに出ている"))
def _whole(work, name):
    cells = table_rows(work.page).locator("td:last-child")
    expect(cells).to_have_text([re.compile("^" + re.escape(name) + "$")] * 3)
    assert cells.evaluate_all(WHOLE), cells.evaluate_all("all => all.map(c => [c.scrollWidth, c.clientWidth])")


@then("一覧は横に送れない")
def _no_side_scroll(work):
    table = work.page.get_by_role("table", name="契約単価の一覧", exact=True)
    sizes = table.evaluate("e => [e.parentElement.scrollWidth, e.parentElement.clientWidth]")
    assert sizes[0] <= sizes[1], sizes
