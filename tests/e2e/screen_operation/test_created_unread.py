"""登録はできたが、登録した 1 件を読み込めなかったとき（医療機関・請求先・商品。PA-11・DC-254）。

契約単価と利用者（test_list_unread.py）と同じに、エラー案内の画面に替えず、窓 1 つで知らせて「読み直す」で開けるようにする。
"""
from __future__ import annotations

import re
import types

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import LOGINS, URLS, button, field, press, window, windows
from test_return_mark import new_billing, new_institution, new_product
from test_tab_input_kept import BROKEN, INSTITUTION, PRODUCT, Server, page_of
from test_working_fields import BILLING

UNREAD = "最新の内容を読み直せませんでした。「読み直す」を選んでください。"
CASES = {
    "医療機関": ("営業事務", "/sc-06", "institutions", new_institution, "医療機関名",
              {**INSTITUTION, "institution_code": "K003", "institution_name": "サーバーの名前"}),
    "請求先": ("経理", "/sc-29", "billing-parties", new_billing, "請求先名", {**BILLING, "billing_code": "K003", "billing_name": "サーバーの名前"}),
    "商品": ("本社の商品部", "/sc-07", "products", new_product, "商品名", {**PRODUCT, "product_code": "K003", "product_name": "サーバーの名前"}),
}


def filled(sign_in, name, found=BROKEN):
    """新しい 1 件の必要な欄を全部入れたところ。登録は受け、登録した 1 件の読み込みには found を返す。"""
    who, path, api, fill, label, data = CASES[name]
    page = sign_in(LOGINS[who], "SC-14")
    server = Server(page)
    server.on("GET", r"/api/internal/billing-parties\?", page_of([BILLING]))
    server.on("GET", r"/api/internal/billing-parties/B0001$", (200, BILLING))
    for kind, item in (("sales-offices", {"code": "L001", "name": "架空の営業所"}), ("device-classes", {"code": "1", "name": "架空の分類"}),
                       ("tax-categories", {"code": "T10", "name": "架空の税区分", "tax_rate": 0.1, "valid_from": "2020-01-01"})):
        server.on("GET", rf"/api/internal/codes/{kind}$", (200, {"items": [{**item, "active": True}]}))
    server.on("GET", rf"/api/internal/{api}/K003$", found or (200, data))
    server.on("POST", rf"/api/internal/{api}$", (201, {}))
    page.goto(URLS["internal"] + path)
    page.wait_for_load_state("networkidle")
    fill(page)
    if name == "医療機関":
        page.get_by_role("tab", name=re.compile("^基本")).click()
    return types.SimpleNamespace(page=page, server=server, label=label, name=name,
                                 repair=lambda: server.on("GET", rf"/api/internal/{api}/K003$", (200, data)))


@pytest.mark.e2e
@pytest.mark.parametrize("name", CASES)
def test_登録した_1_件を読めなくても_画面と入れた値が残り_読み直すで開ける(sign_in, name):
    made = filled(sign_in, name)
    page, typed = made.page, field(made.page, made.label)
    before = typed.input_value()
    press(page, "F9")
    expect(window(page, "エラー")).to_contain_text(f"{name}を登録しました。{UNREAD}")
    expect(windows(page)).to_have_count(1)
    button(windows(page), "閉じる").click()
    expect(windows(page)).to_have_count(0)
    expect(button(page, "読み直す")).to_be_focused()
    expect(typed).to_have_value(before)
    # 同じ中身をもう一度登録させない。入れた値は登録済みなので、読めるまで直させない
    expect(button(page, f"{name}を登録")).to_have_count(0)
    press(page, "F9")
    assert len(made.server.sent("POST")) == 1
    expect(typed).to_have_js_property("readOnly", True)
    # 直らないうちの「読み直す」は、窓で知らせてボタンを残す
    button(page, "読み直す").click()
    button(window(page, "エラー"), "閉じる").click()
    expect(typed).to_have_value(before)
    made.repair()
    button(page, "読み直す").click()
    expect(typed).to_have_value("サーバーの名前")
    expect(button(page, f"{name}を変更").first).to_be_visible()
    expect(button(page, "読み直す")).to_have_count(0)
    expect(windows(page)).to_have_count(0)


@pytest.mark.e2e
@pytest.mark.parametrize("name", CASES)
def test_読めないまま一覧へ戻るときは_捨てるかを聞かない(sign_in, name):
    made = filled(sign_in, name)
    press(made.page, "F9")
    button(windows(made.page), "閉じる").click()
    button(made.page, "一覧へ戻る").click()
    expect(made.page).to_have_url(re.compile("/sc-21$"))
    expect(windows(made.page)).to_have_count(0)


@pytest.mark.e2e
@pytest.mark.parametrize("name", CASES)
def test_読めたときは_完了の窓_1_つで_登録した_1_件が変更で開く(sign_in, name):
    made = filled(sign_in, name, found=None)
    page = made.page
    press(page, "F9")
    expect(window(page, "完了")).to_contain_text(f"{name}を登録しました")
    expect(windows(page)).to_have_count(1)
    button(windows(page), "閉じる").click()
    expect(page).to_have_url(re.compile("code=K003$"))
    expect(field(page, made.label)).to_have_value("サーバーの名前")
    expect(button(page, f"{name}を変更").first).to_be_visible()
    expect(page.get_by_role("main").locator("input:focus, select:focus, button:focus")).to_have_count(1)
    # 開き直しても同じ 1 件が変更で開く
    page.reload()
    expect(button(page, f"{name}を変更").first).to_be_visible()
