"""一覧へ戻ったときの行の印（SC-21。PA-02）。マウスで戻っても見えることと、登録した直後も登録した行を選ぶこと。

選んだ行の見た目（淡い地と、行の頭の太い線）は、右に登録の欄のある一覧の選んだ行と同じにする。
"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import LOGINS, URLS, button, field, press, windows
from test_return_to_row import install, open_third, rows_of, table_rows
from test_tab_input_kept import INSTITUTION, PRODUCT, Server, page_of

LOOK = """e => { const s = getComputedStyle(e.cells[0]);
  return [s.backgroundColor, s.borderInlineStartWidth, s.borderInlineStartStyle, s.borderInlineStartColor] }"""
TEXT_LEFT = """e => { const r = document.createRange(); r.selectNodeContents(e.cells[0]); return r.getBoundingClientRect().left }"""


def chosen_look(sign_in):
    """右に登録の欄のある一覧（契約単価登録）の、選んだ行の見た目。どの役割の試験でも、この画面を使える営業事務で開く。"""
    other = sign_in(LOGINS["営業事務"], "SC-14")
    Server(other).on("GET", r"/api/internal/contract-prices\?", lambda _: page_of(rows_of("契約単価")[:3]))
    other.goto(URLS["internal"] + "/sc-08?institution=K001&product=P0000001&from=2027-04-01")
    row = other.get_by_role("region", name="一覧", exact=True).locator("tbody tr[aria-selected=true]")
    expect(row).to_have_count(1)
    return row.evaluate(LOOK)


@pytest.mark.e2e
@pytest.mark.parametrize("how", ["マウス", "Esc"])
@pytest.mark.parametrize("who,tab", [("営業事務", "医療機関"), ("経理", "請求先"), ("本社の商品部", "商品"), ("営業事務", "契約単価")])
def test_戻った行に_選んだ行と同じ印が付く(sign_in, who, tab, how):
    opened = open_third(sign_in, who, tab)
    page = opened.page
    if how == "Esc":
        press(page, "Escape")
    else:
        button(page, "一覧へ戻る").click()
    row = table_rows(page).nth(2)
    expect(row).to_be_focused()
    expect(row).to_have_attribute("aria-current", "true")
    expect(page.locator("tbody tr[aria-current]")).to_have_count(1)
    plain = table_rows(page).nth(3)
    assert row.evaluate(LOOK) == chosen_look(sign_in) != plain.evaluate(LOOK)
    assert abs(row.evaluate(TEXT_LEFT) - plain.evaluate(TEXT_LEFT)) < 0.5     # 印の分で字を動かさない


@pytest.mark.e2e
def test_開く前の一覧には印が無い(sign_in):
    page = sign_in(LOGINS["営業事務"], "SC-14")
    install(Server(page), "医療機関", rows_of("医療機関"))
    page.goto(URLS["internal"] + "/sc-21")
    expect(table_rows(page).first).to_be_visible()
    expect(page.locator("tbody tr[aria-current]")).to_have_count(0)


# ---------------------------------------------------------------- 新しく登録した直後
def new_institution(page):
    for name, value in (("医療機関コード", "K003"), ("医療機関名", "架空の医療機関 003"), ("医療機関名カナ", "カクウ"), ("住所", "架空の住所"),
                        ("電話番号", "00-0000-0001")):
        field(page, name).fill(value)
    for name, value in (("医療機関種別", "病院"), ("担当営業所", "L001")):
        field(page, name).select_option(value)
    page.get_by_role("tab", name=re.compile("^請求の設定")).click()
    field(page, "請求先").fill("B0001")
    press(page, "Tab")
    page.wait_for_load_state("networkidle")


def new_billing(page):
    for name, value in (("請求先コード", "K003"), ("請求先名", "架空の請求先 003"), ("郵便番号", "000-0000"), ("住所", "架空の住所")):
        field(page, name).fill(value)


def new_product(page):
    for name, value in (("商品コード", "K003"), ("商品名", "架空の商品 003"), ("販売単位", "箱"), ("最小単位", "個"), ("入数", "10")):
        field(page, name).fill(value)
    field(page, "医療機器分類").select_option("1")
    field(page, "税区分").select_option("T10")


def new_contract(page):
    area = page.get_by_role("region", name="契約単価", exact=True)
    for name, value in (("医療機関", "K003"), ("商品", "P0000001")):
        field(area, name).fill(value)
        field(area, name).press("Tab")
    field(area, "適用開始日").fill("2027-04-01")
    field(area, "契約単価").fill("900")
    page.wait_for_load_state("networkidle")


NEW = {
    "医療機関": ("営業事務", "医療機関を登録", new_institution),
    "請求先": ("経理", "請求先を登録", new_billing),
    "商品": ("本社の商品部", "商品を登録", new_product),
    "契約単価": ("営業事務", "契約単価を登録", new_contract),
}


def register(sign_in, tab, listed=True):
    """一覧から新しく登録し、登録した 1 件が開いた画面から、マウスで一覧へ戻る。"""
    who, label, fill = NEW[tab]
    page = sign_in(LOGINS[who], "SC-14")
    server, rows = Server(page), rows_of(tab)[:5]
    added, before = rows[2], rows[:2] + rows[3:]
    server.on("GET", r"/api/internal/billing-parties/B0001$", (200, {"billing_code": "B0001", "billing_name": "架空の請求先", "billing_type":
              "医療機関ごと", "closing_day_type": "月末", "address": "架空の住所", "institutions": [], "version": 1}))
    server.on("GET", r"/api/internal/institutions/K003$", (200, {**INSTITUTION, "institution_code": "K003"}))
    server.on("GET", r"/api/internal/products/P0000001$", (200, PRODUCT))
    # 選択肢は手元の DB の中身に頼らない
    for kind, item in (("sales-offices", {"code": "L001", "name": "架空の営業所"}), ("device-classes", {"code": "1", "name": "架空の分類"}),
                       ("tax-categories", {"code": "T10", "name": "架空の税区分", "tax_rate": 0.1, "valid_from": "2020-01-01"})):
        server.on("GET", rf"/api/internal/codes/{kind}$", (200, {"items": [{**item, "active": True}]}))
    shown = list(before)
    install(server, tab, shown)
    api = {"医療機関": "institutions", "請求先": "billing-parties", "商品": "products", "契約単価": "contract-prices"}[tab]

    def made(_):
        shown[:] = rows if listed else before
        if tab == "契約単価":
            server.on("GET", r"/api/internal/contract-prices\?.*institution_code=K003", page_of([added]))
        else:
            server.on("GET", rf"/api/internal/{api}/K003$", (200, added))
        return 200, {}

    server.on("POST", rf"/api/internal/{api}$", made)
    page.goto(URLS["internal"] + "/sc-21")
    page.get_by_role("tab", name=tab, exact=True).click()
    expect(table_rows(page).first).to_be_visible()
    press(page, "F2")
    expect(page).not_to_have_url(re.compile("/sc-21"))
    page.wait_for_load_state("networkidle")
    fill(page)
    button(page, label).click()
    expect(windows(page)).to_contain_text("登録しました")
    button(windows(page), "閉じる").click()
    page.wait_for_load_state("networkidle")
    button(page, "一覧へ戻る").click()
    expect(page).to_have_url(re.compile("/sc-21$"))
    expect(table_rows(page).first).to_be_visible()
    return page


@pytest.mark.e2e
@pytest.mark.parametrize("tab", NEW)
def test_新しく登録した直後に戻ると_登録した行が選ばれている(sign_in, tab):
    page = register(sign_in, tab)
    row = table_rows(page).nth(2)
    expect(row).to_contain_text("003")
    expect(row).to_be_focused()
    expect(row).to_have_attribute("aria-current", "true")


@pytest.mark.e2e
def test_登録した行がそのページに無いときは_どの行も選ばない(sign_in):
    page = register(sign_in, "医療機関", listed=False)
    page.wait_for_load_state("networkidle")
    expect(page.locator("tbody tr[aria-current]")).to_have_count(0)
    assert page.evaluate("document.activeElement.closest('tbody')") is None
