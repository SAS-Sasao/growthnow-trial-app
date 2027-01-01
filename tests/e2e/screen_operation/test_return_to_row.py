"""マスタ一覧の行を開いて戻ったときに、開いていた行が選ばれている（SC-21。DC-255）。

一覧と開く 1 件の応答はここで決める（行の数と並びを、いつも同じにするため）。
"""
from __future__ import annotations

import re
import types
from urllib.parse import parse_qs, urlparse

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import IT, LOGINS, URLS, field, press
from test_tab_input_kept import INSTITUTION, PRODUCT, Server, page_of
from test_working_fields import BILLING, CONTRACT

COUNT = 60
# タブ: (一覧の API, 1 件の元, 行ごとに替える項目, 1 件の API（契約単価は一覧の API で 1 件を引く）)
TABS = {
    "医療機関": ("/api/internal/institutions", INSTITUTION, "institution_code", "institution_name"),
    "請求先": ("/api/internal/billing-parties", BILLING, "billing_code", "billing_name"),
    "商品": ("/api/internal/products", PRODUCT, "product_code", "product_name"),
    "契約単価": ("/api/internal/contract-prices", CONTRACT, "institution_code", "institution_name"),
}


def rows_of(tab):
    _, base, code, name = TABS[tab]
    return [{**base, code: f"K{no:03}", name: f"架空の{tab} {no:03}"} for no in range(1, COUNT + 1)]


def install(server, tab, rows):
    path, _, code, _ = TABS[tab]

    def listed(request):
        asked = {k: v[0] for k, v in parse_qs(urlparse(request.url).query).items()}
        if asked.get(code):
            return page_of([r for r in rows if r[code] == asked[code]])
        page, size = int(asked.get("page", 1)), int(asked.get("size", 50))
        return 200, {"items": rows[(page - 1) * size:page * size], "page": page, "size": size, "total": len(rows)}

    server.on("GET", re.escape(path) + r"\?", listed)
    server.on("GET", re.escape(path) + r"/K\d+$", lambda request: (200, next(r for r in rows if request.url.endswith(r[code]))))


def table_rows(page):
    return page.get_by_role("region", name="一覧", exact=True).locator("tbody tr")


def go_to_third(sign_in, who, tab):
    """2 ページ目の 3 行目まで、キーだけで移る。"""
    page = sign_in(LOGINS["本社の商品部"] if who == "商品部" else LOGINS.get(who, IT), "SC-14")
    server, rows = Server(page), rows_of(tab)
    install(server, tab, rows)
    page.goto(URLS["internal"] + "/sc-21")
    page.get_by_role("tab", name=tab, exact=True).click()
    table_rows(page).first.focus()
    press(page, "PageDown")
    expect(page.get_by_text(re.compile(r"^2 / \d+ページ$"))).to_be_visible()
    expect(table_rows(page).first).to_be_focused()
    press(page, "ArrowDown")
    press(page, "ArrowDown")
    row = table_rows(page).nth(2)
    expect(row).to_be_focused()
    return types.SimpleNamespace(page=page, server=server, rows=rows, key=row.get_attribute("data-row-key"))


def open_third(sign_in, who, tab):
    opened = go_to_third(sign_in, who, tab)
    press(opened.page, "Enter")
    expect(opened.page).not_to_have_url(re.compile("/sc-21"))
    opened.page.wait_for_load_state("networkidle")
    return opened


@pytest.mark.e2e
@scenario("sales/screen_operation.feature", "一覧から開いた画面から戻ると、開いていた行が選ばれている")
def test_開いていた行が選ばれている():
    pass


@given(parsers.re(r"(?P<who>.+?)がマスタ一覧の(?P<tab>.+?)のタブで、2 ページ目の 3 行目を開いている"), target_fixture="opened")
def _opened(sign_in, who, tab):
    return open_third(sign_in, who, tab)


@when("その人が Esc で一覧へ戻る")
def _back(opened):
    press(opened.page, "Escape")
    expect(opened.page).to_have_url(re.compile("/sc-21$"))


@then("2 ページ目が出て、開いていた行が選ばれている")
def _chosen(opened):
    page = opened.page
    expect(page.get_by_text(re.compile(r"^2 / \d+ページ$"))).to_be_visible()
    row = table_rows(page).nth(2)
    expect(row).to_be_focused()
    expect(row).to_be_in_viewport(ratio=0.99)
    assert row.get_attribute("data-row-key") == opened.key
    # 続きの行へ、そのまま矢印で移れる
    press(page, "ArrowDown")
    expect(table_rows(page).nth(3)).to_be_focused()


@pytest.mark.e2e
def test_元の行が無いときは選び直さない(sign_in):
    opened = open_third(sign_in, "営業事務", "医療機関")
    opened.rows[:] = [r for r in opened.rows if r["institution_code"] != opened.key]
    press(opened.page, "Escape")
    expect(table_rows(opened.page).first).to_be_visible()
    opened.page.wait_for_load_state("networkidle")
    assert opened.page.evaluate("document.activeElement.tagName") == "BODY"


@pytest.mark.e2e
def test_読み込みの間に選んだ欄からは移らない(sign_in):
    opened = open_third(sign_in, "営業事務", "医療機関")
    page = opened.page
    opened.server.hold.add("GET")
    press(page, "Escape")
    name = field(page, "医療機関名")
    name.fill("架空")
    opened.server.release("GET")
    expect(table_rows(page).first).to_be_visible()
    expect(name).to_be_focused()


@pytest.mark.e2e
def test_選ぶのは戻ったときの1回だけ(sign_in):
    opened = open_third(sign_in, "営業事務", "医療機関")
    page = opened.page
    press(page, "Escape")
    expect(table_rows(page).nth(2)).to_be_focused()
    press(page, "Escape")
    expect(page).to_have_url(re.compile("/menu$"))
    page.get_by_role("main").get_by_role("link", name=re.compile("^マスタ一覧")).or_(
        page.get_by_role("main").get_by_role("button", name=re.compile("^マスタ一覧"))).first.click()
    expect(table_rows(page).first).to_be_visible()
    page.wait_for_load_state("networkidle")
    assert page.evaluate("document.activeElement.closest('tbody')") is None
