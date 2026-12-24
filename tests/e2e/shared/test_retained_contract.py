"""検索条件の保持（state-retained）と、帳票ごとの PDF の出し分け（pt-05。SC-10）。"""
import pathlib
import re

import pytest
import yaml
from e2e_shared_kit import button
from playwright.sync_api import expect

ROOT = pathlib.Path(__file__).resolve().parents[3]
ENTERED = "架空の条件"


@pytest.fixture
def retained(open_screen):
    """条件を入れ、画面を開き直しても残ることまで確かめた状態。空になる確かめが初めから空で通らないようにする。"""
    page = open_screen("state-retained")
    expect(page.locator("h1")).to_have_text("検索条件の保持")
    field = page.get_by_role("textbox", name="保持する条件", exact=True)
    expect(field).to_have_value("")
    field.fill(ENTERED)
    button(page, "画面を開き直す").click()
    expect(field).to_have_value(ENTERED)
    return page, field


def test_開き直しても条件が残る(retained):
    page, field = retained
    button(page, "画面を開き直す").click()
    expect(field).to_have_value(ENTERED)


def test_利用者が替わると空で_元に戻しても空のまま(retained):
    page, field = retained
    switch = button(page, "別の利用者に替える")
    switch.click()  # a から b
    expect(field).to_have_value("")
    switch.click()  # b から a
    expect(field).to_have_value("")
    button(page, "画面を開き直す").click()
    expect(field).to_have_value("")


def test_ログアウトしてログインし直すと空(retained):
    page, field = retained
    button(page, "ログアウトする").click()
    expect(field).to_have_count(0)
    button(page, "ログインする").click()
    expect(field).to_have_value("")


def test_期限切れの後は空(retained):
    page, field = retained
    button(page, "期限を切らす").click()  # 1 秒後に見本が期限切れを下げ、欄が開き直る
    expect(field).to_have_value("")
    button(page, "画面を開き直す").click()
    expect(field).to_have_value("")


def test_枠ごと付け直して利用者が替わっても条件を捨てる(retained):
    page, field = retained
    switch = button(page, "別の枠で別の利用者に替える")
    expect(switch).to_be_visible()
    switch.click()  # ShellProvider ごと付け直して a から b
    expect(field).to_have_value("")
    switch.click()  # b から a
    expect(field).to_have_value("")


def test_ログアウトの後に遅れて書いた条件は残らない(page, open_screen):
    page.clock.install()  # 実時間を待たずに、予約した書き込みの時刻を過ぎる
    open_screen("state-retained")
    field = page.get_by_role("textbox", name="保持する条件", exact=True)
    field.fill(ENTERED)
    button(page, "画面を開き直す").click()
    expect(field).to_have_value(ENTERED)
    expect(button(page, "遅れて条件を書く")).to_be_visible()
    button(page, "遅れて条件を書く").click()  # 0.5 秒後の書き込みを予約して、すぐログアウトする
    expect(field).to_have_count(0)
    page.clock.run_for(1000)
    button(page, "ログインする").click()
    expect(field).to_have_value("")
    button(page, "画面を開き直す").click()
    expect(field).to_have_value("")


def test_pt05_PDFで出すは預託在庫消費一覧だけ(open_screen):
    design = yaml.safe_load((ROOT / "specs/design/sales/screens/SC-10.yaml").read_text(encoding="utf-8"))
    kind = next(s["type"] for s in design["search"] if s["name"] == "帳票")
    reports = re.fullmatch(r"enum\((.+)\)", kind).group(1).split(",")
    trigger = next(e["trigger"] for e in design["events"] if e["trigger"].startswith("PDF で出す"))
    with_pdf = [r for r in reports if r in trigger]
    assert with_pdf == ["預託在庫消費一覧"], trigger

    page = open_screen("pt-05")
    select = page.get_by_role("combobox", name="帳票", exact=True)
    expect(select).to_be_visible()
    for report in [*reports, reports[0]]:  # 出た後に戻すと消えることも見る
        select.select_option(label=report)
        expect(button(page, "CSV で出す")).to_be_visible()
        expect(button(page, "PDF で出す")).to_have_count(1 if report in with_pdf else 0)


# ---- 検索条件の保持（PA-03 の見本）
@pytest.mark.parametrize("logout", [False, True], ids=["戻ると残る", "ログアウトすると既定"])
def test_pa03_検索条件の保持(open_screen, logout):
    page = open_screen("pa-03")
    field = page.get_by_label("から").first
    expect(field).to_be_visible()
    default = field.input_value()
    entered = "2026-01-05" if default != "2026-01-05" else "2026-01-06"
    field.fill(entered)
    field.press("Enter")

    def leave_and_return():
        index = page.locator('a[href="/catalog"]').first
        expect(index).to_be_visible()
        index.click()  # 読み込み直さず、画面の中の移動で行き来する
        page.locator('a[href$="/catalog/pa-03"]').first.click()
        expect(page).to_have_url(re.compile(r"/catalog/pa-03$"))
        expect(field).to_be_visible()

    expected = entered
    if logout:
        out = button(page, "ログアウトしたとき")
        expect(out).to_be_visible()
        out.click()
        expected = default
    leave_and_return()
    expect(field).to_have_value(expected)
    assert page.evaluate("[sessionStorage.length, localStorage.length]") == [0, 0]
