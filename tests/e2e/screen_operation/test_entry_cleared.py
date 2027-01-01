"""登録が済むか「新しく入れる」で画面が欄を空に戻したら、欄の下の誤りも消える（PA-15・PA-22）。

欄を Tab で離れながら入れる。離れたことを覚えたまま画面が欄を空にすると、触っていない欄に必須の誤りが出るため。
"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import PC, URLS, button, entry, field, press, route, window, windows
from test_tab_input_kept import INSTITUTION, PRODUCT, enter, open_tab, page_of, panel
from test_working_fields import CONTRACT

LICENSE = {"license_type_code": "K1", "valid_from": "2026-01-01", "valid_to": "2030-12-31", "license_no": "K-1", "verified_on": "2026-01-05",
           "verified_by": "U1", "version": 1}


def enter_all(scope, values):
    """欄に値を入れ、Tab で離れる。"""
    for name, value in values:
        box = field(scope, name)
        box.select_option(value) if box.evaluate("e => e.tagName") == "SELECT" else box.fill(value)
        box.press("Tab")


def no_marks(scope, *names):
    """欄は空に戻っていて、誤りの印と文が 1 つも無い。"""
    for name in names:
        expect(field(scope, name)).to_have_value("")
    scope.page.wait_for_timeout(200)
    expect(scope.locator("[aria-invalid=true]")).to_have_count(0)
    # コードの欄は、読み上げのために文の置き場所だけをいつも置く。中身のある文が無いことを見る
    expect(scope.locator("[data-field-error]").filter(has_text=re.compile(r"\S"))).to_have_count(0)


def institution(server):
    # 選択肢は手元の DB の中身に頼らない
    server.on("GET", r"/api/internal/codes/distribution-centers$", (200, {"items": [{"code": "C001", "name": "架空の物流センター", "active": True}]}))
    server.on("GET", r"/api/internal/codes/license-types$", (200, {"items": [{"code": "K1", "name": "架空の許可", "active": True}]}))
    server.on("GET", r"/api/internal/institutions/H0001$", (200, {**INSTITUTION, "licenses": [LICENSE]}))
    server.on("POST", r"/api/internal/institutions/H0001/", (200, {}))


TABS = {
    "納品先": ("営業事務", "納品先を足す", (("納品先コード", "D0009"), ("納品先名", "架空の別館"), ("納品先の住所", "架空の納品先"),
                                  ("出荷物流センター", "C001"), ("利用状態", "利用中")), ("納品先コード", "納品先名", "納品先の住所", "出荷物流センター")),
    "販売許可": ("品質保証・薬事", "販売許可を登録", (("許可種別", "K1"), ("有効開始日", "2027-01-01"), ("有効期限", "2031-12-31"), ("許可番号", "K-2"),
                                      ("確認日", "2027-01-01")), ("許可種別", "有効開始日", "有効期限", "許可番号")),
}


@pytest.mark.e2e
@pytest.mark.parametrize("how", ["ボタン", "F9"])
@pytest.mark.parametrize("name", TABS)
def test_医療機関の区画に足した後の空の欄に誤りを出さない(sign_in, name, how):
    who, label, values, empty = TABS[name]
    page, _ = enter(sign_in, who, "/sc-06?code=H0001", institution)
    open_tab(page, name)
    area = panel(page, name)
    enter_all(area, values)
    if how == "F9":
        field(area, values[1][0]).focus()
        press(page, "F9")
    else:
        button(page, label).click()
    expect(window(page, "完了")).to_be_visible()
    no_marks(area, *empty)
    button(windows(page), "閉じる").click()
    no_marks(area, *empty)


@pytest.mark.e2e
def test_標準単価を足した後の空の欄に誤りを出さない(sign_in):
    def install(server):
        server.on("GET", r"/api/internal/products/P0000001$", (200, PRODUCT))
        server.on("POST", r"/standard-prices$", (200, {}))

    page, _ = enter(sign_in, "本社の商品部", "/sc-07?code=P0000001", install)
    open_tab(page, "標準単価の履歴")
    area = panel(page, "標準単価の履歴")
    enter_all(area, (("適用開始日", "2027-04-01"), ("標準単価", "1200")))
    field(area, "適用開始日").focus()
    press(page, "F9")
    button(windows(page), "はい（足す）").click()
    expect(window(page, "完了")).to_be_visible()
    button(windows(page), "閉じる").click()
    no_marks(area, "適用開始日", "標準単価")


@pytest.mark.e2e
def test_パスワードを再設定した後の空の欄に誤りを出さない(new_page):
    page = new_page(**PC)
    page.route("**/api/auth/password-reset/confirm", lambda call: call.fulfill(status=200, json={}))
    page.goto(URLS["internal"] + route("SC-31") + "?token=kakuu")
    form, names = page.locator("main form"), ("新しいパスワード", "新しいパスワード（確認用）")
    enter_all(form, [(name, "umi-sora-2029-kaze") for name in names])          # 架空の値
    button(page, "パスワードを設定").click()
    expect(window(page, "完了")).to_be_visible()
    no_marks(form, *names)


@pytest.mark.e2e
@pytest.mark.parametrize("who,path,tab,left", [
    ("営業事務", "/sc-06?code=H0001", "納品先", "納品先名"),
    ("営業事務", "/sc-08", None, "契約単価"),
    ("情報システム部", "/users", None, "氏名"),
])
def test_新しく入れるにすると_空のまま離れた欄の誤りも消える(sign_in, who, path, tab, left):
    def install(server):
        institution(server)
        server.on("GET", r"/api/internal/contract-prices\?", page_of([CONTRACT]))

    page, _ = enter(sign_in, who, path, install)
    if tab:
        open_tab(page, tab)
    area = panel(page, tab) if tab else page.get_by_role("region", name="契約単価", exact=True) if "08" in path else entry(page)
    field(area, left).focus()
    press(page, "Tab")
    expect(field(area, left)).to_have_attribute("aria-invalid", "true")
    press(page, "F2")
    no_marks(area, left)


@pytest.mark.e2e
def test_空のまま離れた欄には_今までどおり誤りを出す(sign_in):
    """消しすぎない: 足した後でも、利用者が空のまま離れた欄には誤りを出す。"""
    page, _ = enter(sign_in, "営業事務", "/sc-06?code=H0001", institution)
    open_tab(page, "納品先")
    area = panel(page, "納品先")
    enter_all(area, TABS["納品先"][2])
    button(page, "納品先を足す").click()
    button(windows(page), "閉じる").click()
    field(area, "納品先名").focus()
    press(page, "Tab")
    expect(area.get_by_text(re.compile("納品先名を入れてください"))).to_be_visible()
