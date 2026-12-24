"""検索条件の保持（state-retained）と、帳票ごとの PDF の出し分け（pt-05。SC-10）。"""
import pathlib
import re

import pytest
import yaml
from playwright.sync_api import expect

ROOT = pathlib.Path(__file__).resolve().parents[3]
ENTERED = "架空の条件"


def button(page, name):
    return page.get_by_role("button", name=name, exact=True)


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
