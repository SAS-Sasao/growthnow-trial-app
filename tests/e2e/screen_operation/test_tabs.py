"""区画を切り替えるタブ（順 6。医療機関マスタ登録の 4 本と、営業日カレンダー登録のほかの月の変更の 1 本）。

「病院 A」は手元の見本の医療機関（LOCAL001）。見本の中身は保存しない。新しく登録する医療機関は、シナリオごとに新しいコードで作る。
"""
from __future__ import annotations

import re
import types
import uuid

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import IT, LOGINS, URLS, base, bottom_bar, button, control, field, window, windows

FEATURE = "sales/screen_operation.feature"
CLERK, ACCOUNTANT = LOGINS["営業事務"], LOGINS["経理"]
PHONE, DESTINATION = "00-0000-9999", "架空の病院 直しかけ"


def bind(name):
    return lambda fn: pytest.mark.e2e(scenario(FEATURE, name)(fn))


@bind("タブを替えても入力は残り、入力の残るタブが分かる")
def test_入力の残るタブ():
    pass


@bind("戻るときは、開いていないタブの入力も見て 1 回だけ聞く")
def test_戻るときは1回だけ聞く():
    pass


@bind("開いていないタブに誤りがあると、そのタブが開く")
def test_誤りのタブが開く():
    pass


@bind("医療機関を登録すると、登録するまで押せなかったタブが押せる")
def test_登録すると押せる():
    pass


@bind("ほかの月に保存していない変更があることが分かる")
def test_ほかの月の変更():
    pass


# ---------------------------------------------------------------- タブ
def tab(page, name):
    """タブの名前には、「入力中」か「誤り N 件」が後に続くことがある。"""
    return page.get_by_role("tab", name=re.compile("^" + re.escape(name)))


def open_tab(page, name):
    tab(page, name).click()
    expect(tab(page, name)).to_have_attribute("aria-selected", "true")


def panel(page, name):
    return page.get_by_role("tabpanel", name=re.compile("^" + re.escape(name)))


def hospital_a(sign_in):
    page = sign_in(CLERK, "SC-06")
    page.goto(URLS["internal"] + "/sc-06?code=LOCAL001")
    expect(field(panel(page, "基本"), "医療機関名")).to_have_value(re.compile("架空の病院"))
    return page


@given("営業事務が「病院 A」を医療機関マスタ登録で開き、「基本」のタブで電話番号を直している")
def _editing(sign_in):
    page = hospital_a(sign_in)
    field(panel(page, "基本"), "電話番号").fill(PHONE)


@when(parsers.parse("営業事務が「{name}」のタブを開く"))
def _open_tab(work, name):
    tab(work.page, name).click()


@then(parsers.parse("確認の窓は出ずに「{name}」のタブが開く"))
def _opened(work, name):
    expect(tab(work.page, name)).to_have_attribute("aria-selected", "true")
    expect(panel(work.page, name)).to_be_visible()
    expect(windows(work.page)).to_have_count(0)


@then(parsers.parse("「{name}」のタブの名前の後に「入力中」と出る"))
def _typing(work, name):
    expect(tab(work.page, name)).to_have_text(re.compile("^" + re.escape(name) + r"\s*入力中$"))


@then("「基本」のタブに戻ると、直した電話番号が残っている")
def _kept(work):
    open_tab(work.page, "基本")
    expect(field(panel(work.page, "基本"), "電話番号")).to_have_value(PHONE)


@given("営業事務が「病院 A」の「基本」と「納品先」のタブに入力を残し、「90 日未満の了承」のタブを開いている")
def _two_tabs(sign_in):
    page = hospital_a(sign_in)
    field(panel(page, "基本"), "電話番号").fill(PHONE)
    open_tab(page, "納品先")
    field(panel(page, "納品先"), "納品先名").fill(DESTINATION)
    open_tab(page, "90 日未満の了承")


@when("営業事務が一覧へ戻る")
def _back(work):
    button(work.page, "一覧へ戻る").click()


@then(parsers.parse("確認の窓が 1 つだけ出て、「{text}」と出る"))
def _one_window(work, text):
    expect(window(work.page, "確認")).to_contain_text(text)
    expect(windows(work.page)).to_have_count(1)


@then("窓の対象に「基本」と「納品先」が並んでいる")
def _targets(work):
    expect(window(work.page, "確認")).to_contain_text(re.compile("基本.*納品先"))
    expect(window(work.page, "確認")).not_to_contain_text("90 日未満の了承")


# ---------------------------------------------------------------- 新しい医療機関
def fill_new_hospital(sign_in, new_api, work, name):
    """新しい請求先を経理の API で作り、基本と請求の設定のタブを入れる。name を None にすると医療機関名を空のまま残す。"""
    mark = uuid.uuid4().hex[:8].upper()
    work.made = types.SimpleNamespace(code="H" + mark, name=name, billing="B" + mark)
    made = new_api("internal", base.sample_user(ACCOUNTANT)).call("POST", "/api/internal/billing-parties", {
        "billing_code": work.made.billing, "billing_name": "架空の請求先", "billing_type": "医療機関ごと",
        "postal_code": "000-0000", "address": "架空の住所"})
    assert made.ok, (made.status, made.text())
    page = sign_in(CLERK, "SC-06")
    expect(tab(page, "基本")).to_have_attribute("aria-selected", "true")
    basic = panel(page, "基本")
    field(basic, "医療機関コード").fill(work.made.code)
    if name is not None:
        field(basic, "医療機関名").fill(name)
    field(basic, "医療機関名カナ").fill("カクウビョウイン")
    field(basic, "医療機関種別").select_option("病院")
    field(basic, "担当営業所").select_option("L001")
    open_tab(page, "請求の設定")
    billing = field(panel(page, "請求の設定"), "請求先")
    billing.fill(work.made.billing)
    billing.press("Tab")
    page.wait_for_load_state("networkidle")
    return page


@given("営業事務が新しい医療機関の医療機関名を空のままにし、「Web 注文と EDI」のタブを開いている")
def _no_name(sign_in, new_api, work):
    open_tab(fill_new_hospital(sign_in, new_api, work, None), "Web 注文と EDI")


@given("営業事務が新しい医療機関の必要な項目を全部入れている")
def _all_filled(sign_in, new_api, work):
    page = fill_new_hospital(sign_in, new_api, work, "架空の新しい病院")
    expect(tab(page, "納品先")).to_be_disabled()


@when("営業事務が医療機関を登録し、エラーの窓を閉じる")
def _register_wrong(work):
    button(work.page, "医療機関を登録").click()
    expect(window(work.page, "エラー")).to_contain_text("医療機関名")
    button(windows(work.page), "閉じる").click()


@when("営業事務が医療機関を登録し、完了の窓を閉じる")
def _register(work):
    button(work.page, "医療機関を登録").click()
    expect(window(work.page, "完了")).to_contain_text("医療機関を登録しました")
    button(windows(work.page), "閉じる").click()


@then("「基本」のタブが開き、医療機関名の欄が選ばれている")
def _wrong_field(work):
    expect(tab(work.page, "基本")).to_have_attribute("aria-selected", "true")
    expect(field(panel(work.page, "基本"), "医療機関名")).to_be_focused()


@then("「基本」のタブに ✕ と誤りの数が出ている")
def _wrong_count(work):
    expect(tab(work.page, "基本")).to_contain_text("✕ 1")
    expect(tab(work.page, "基本")).to_have_accessible_name(re.compile("誤り 1 件"))


@then("登録した医療機関が、変更で開いた画面に出ている")
def _changing(work):
    page = work.page
    expect(page).to_have_url(re.compile(f"code={work.made.code}$"))
    expect(page.get_by_role("main")).to_contain_text(work.made.code)
    # 登録しても開いているタブは変わらない（PA-27）。変更のボタンは、営業事務が直せる基本のタブで見る
    expect(tab(page, "請求の設定")).to_have_attribute("aria-selected", "true")
    open_tab(page, "基本")
    expect(control(page, "医療機関を変更")).to_be_visible()
    expect(button(page, "医療機関を登録")).to_have_count(0)


@then("「納品先」のタブが押せる")
def _pressable(work):
    expect(tab(work.page, "納品先")).to_be_enabled()
    open_tab(work.page, "納品先")


# ---------------------------------------------------------------- 営業日カレンダー
@given("情報システム部が営業日カレンダー登録で 1 月の 4 日分を直し、まだ保存していない")
def _four_days(sign_in):
    page = sign_in(IT, "SC-35")
    expect(page.get_by_role("main")).to_contain_text("年 1 月")
    days = page.get_by_role("main").get_by_role("checkbox")
    for day in range(4):
        days.nth(day).click()


@when("情報システム部が次の月を出す")
def _next_month(work):
    button(work.page, "次の月").click()
    expect(work.page.get_by_role("main")).to_contain_text("年 2 月")


@then(parsers.parse("下の帯の右の端に「{text}」と出ている"))
def _changed_days(work, text):
    shown = bottom_bar(work.page).get_by_text(text, exact=True)
    expect(shown).to_be_visible()
    right = shown.evaluate("e => innerWidth - e.getBoundingClientRect().right")
    assert 0 <= right <= 24, right
