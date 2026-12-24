"""レビューの後に足した約束（見本の画面の振る舞い）。"""
import pathlib
import re

import pytest
import yaml
from playwright.sync_api import expect

ROOT = pathlib.Path(__file__).resolve().parents[3]


def button(page, name):
    return page.get_by_role("button", name=name, exact=True)


def expect_field_error(page, field, text=None):
    """欄が aria-invalid で、aria-describedby が出ている誤りの文を指す。指した文を返す。"""
    expect(field).to_have_attribute("aria-invalid", "true")
    expect(field).to_have_attribute("aria-describedby", re.compile(r"\S"))
    ids = field.get_attribute("aria-describedby").split()
    shown = [page.locator(f'[id="{i}"]').inner_text().strip() for i in ids if page.locator(f'[id="{i}"]').count()]
    found = [s for s in shown if s and (text is None or text in s)]
    assert found, f"aria-describedby の先に期待の文が無い: {shown}"
    return found[-1]


def test_pa18_見本の読み取りの行の読取方法はバーコード(open_screen):
    entity = yaml.safe_load((ROOT / "specs/design/sales/entities/EN-036.yaml").read_text(encoding="utf-8"))
    kind = next(a["type"] for a in entity["attributes"] if a["name"] == "読取方法")
    barcode, manual = re.fullmatch(r"enum\((.+),(.+)\)", kind).groups()
    page = open_screen("pa-18")
    read = page.get_by_role("button", name=re.compile("読み取")).first
    expect(read).to_be_visible()
    rows = page.locator("tbody tr")
    scanned, typed = rows.filter(has_text=barcode), rows.filter(has_text=manual)
    before, before_typed = scanned.count(), typed.count()
    read.click()
    expect(scanned).to_have_count(before + 1)
    expect(typed).to_have_count(before_typed)


def test_pa15_納品希望日が下限より前なら欄の下に出す(open_screen):
    page = open_screen("pa-15")
    field = page.get_by_label("納品希望日").first
    expect(field).to_be_visible()
    field.fill("2026-11-30")
    field.blur()
    expect_field_error(page, field, "2026/12/1 以降")
    message = page.get_by_text("2026/12/1 以降").last
    assert message.bounding_box()["y"] >= field.bounding_box()["y"] + field.bounding_box()["height"] - 1


def test_pa04_数量0は行に誤りを出して欄に結ぶ(open_screen):
    page = open_screen("pa-04")
    row = page.get_by_role("table").first.locator("tbody tr").first
    expect(row.locator("input").first).to_be_visible()
    field = row.get_by_label("数量").first
    expect(field).to_be_visible()
    field.fill("0")
    field.blur()
    message = expect_field_error(page, field)
    expect(row).to_contain_text(message)


def test_pa13_上限超えはMSG_C08を出しC15は出さない(open_screen, msg, ui):
    page = open_screen("pa-13")
    export = button(page, "出荷一覧の CSV を出す")
    expect(export).to_be_visible()
    expect(button(page, "CSV を出す").first).to_be_visible()
    expect(button(page, "PDF を出す").first).to_be_visible()
    export.click()
    expect(page.get_by_text(msg("MSG-C08", 対象="出荷", 上限="60,000")).first).to_be_visible()
    failed = next(m["text"] for m in ui["messages"] if m["id"] == "MSG-C15").split("}")[-1]
    expect(page.get_by_text(failed)).to_have_count(0)


def test_pa14_ログインの期限切れはC06とログインに戻るを出す(open_screen, msg):
    page = open_screen("pa-14")
    expired = button(page, "ログインの期限切れを受けたとき")
    expect(expired).to_be_visible()
    expired.click()
    expect(page.get_by_text(msg("MSG-C06")).first).to_be_visible()
    expect(page.get_by_role("link", name="ログインに戻る").first).to_be_visible()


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


def test_仮のパスワードの画面_題とC19とヘルプ(open_screen, msg):
    page = open_screen("state-first-password")
    expect(page.locator("h1")).to_have_text("パスワード変更")
    expect(page.get_by_text(msg("MSG-C19")).first).to_be_visible()
    entry = page.get_by_role("link", name="ヘルプ・問合せ窓口").or_(button(page, "ヘルプ・問合せ窓口")).first
    expect(entry).to_be_visible()
    entry.click()
    expect(page).to_have_url(re.compile(r"/catalog/state-first-password-help$"))
    expect(page.locator("h1")).to_have_count(1)
    expect(page.locator("h1")).not_to_have_text("パスワード変更")


def test_仮のパスワードの間はほかの画面を開くと変更の画面へ移る(page, urls):
    page.goto(urls["internal"] + "/catalog/state-first-password-other")
    expect(page).to_have_url(re.compile(r"/catalog/state-first-password$"))
    expect(page.locator("h1")).to_have_text("パスワード変更")


def test_pa15_登録を押すと触っていない必須の欄にも誤りを出す(open_screen):
    page = open_screen("pa-15")
    submit = button(page, "登録を押したとき")
    expect(submit).to_be_visible()
    empty = [f for f in page.locator('[aria-required="true"]').all() if f.input_value() == ""]
    assert len(empty) >= 2, "触っていない空の必須の欄が見本に足りない"
    for field in empty:
        expect(field).not_to_have_attribute("aria-invalid", "true")
    expect(page.get_by_label("納品希望日")).to_have_value("")
    submit.click()
    for field in empty:
        expect_field_error(page, field)


def test_上限を超えた一覧は注意と表の両方を出す(open_screen, ui):
    page = open_screen("state-limit-rows")
    text = next(m["text"] for m in ui["messages"] if m["id"] == "MSG-C08")
    pattern = re.escape(text).replace(re.escape("{対象}"), ".+").replace(re.escape("{上限}"), "1,000")
    expect(page.get_by_text(re.compile(pattern)).first).to_be_visible()
    expect(page.get_by_role("table").first.locator("tbody tr").first).to_be_visible()
