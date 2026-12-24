"""動きの約束の追加（2 回目）。pa-05・pa-02・pa-18 の見本。"""
import re

from playwright.sync_api import expect

SLOW_CODE = "H0009"  # 返事に 0.8 秒かかるコード


def code_field(page):
    field = page.get_by_role("textbox", name="医療機関コード", exact=True)
    expect(field).to_be_visible()
    resolved = page.get_by_test_id("resolved")
    expect(resolved).to_have_text("なし")
    return field, resolved


def enter(field, code):
    field.fill(code)
    field.press("Enter")


def named(page):
    return page.locator("[aria-live]").filter(has_text="架空中央病院").first


def test_pa05_打ち直した時点で引けた値を捨てる(open_screen):
    page = open_screen("pa-05")
    field, resolved = code_field(page)
    enter(field, "H0001")
    expect(resolved).to_have_text("H0001")
    field.press("End")
    field.press("9")  # Enter も欄の移動もしない
    expect(resolved).to_have_text("なし")


def test_pa05_無いコードでは引けた値が無い(open_screen, msg):
    page = open_screen("pa-05")
    field, resolved = code_field(page)
    enter(field, "H0001")
    expect(resolved).to_have_text("H0001")
    enter(field, "X9999")
    expect(page.get_by_text(msg("MSG-C22", 対象="医療機関"))).to_be_visible()
    expect(resolved).to_have_text("なし")


def test_pa05_遅れて返った前の返事で上書きしない(page, open_screen):
    page.clock.install()  # 実時間を待たずに、返事の時間を進める
    open_screen("pa-05")
    field, resolved = code_field(page)
    enter(field, SLOW_CODE)
    enter(field, "H0001")
    page.clock.run_for(1500)
    expect(resolved).to_have_text("H0001")
    expect(named(page)).to_be_visible()
    expect(field).to_have_value("H0001")


def test_pa05_期限切れのエラーは欄の下にC06(open_screen, msg):
    page = open_screen("pa-05")
    field, resolved = code_field(page)
    enter(field, "E0001")
    text = msg("MSG-C06")
    shown = page.get_by_text(text)
    expect(shown).to_be_visible()
    expect(field).to_have_attribute("aria-invalid", "true")
    ids = field.get_attribute("aria-describedby").split()
    assert any(text in page.locator(f'[id="{i}"]').inner_text() for i in ids if page.locator(f'[id="{i}"]').count())
    assert shown.bounding_box()["y"] >= field.bounding_box()["y"] + field.bounding_box()["height"] - 1
    expect(resolved).to_have_text("なし")


def test_pa02_別の条件で探し直すと1ページ目に戻る(open_screen):
    page = open_screen("pa-02")
    table = page.get_by_role("table", name="受注の一覧", exact=True)
    block = table.locator("xpath=ancestor::*[.//button[normalize-space()='次へ']][1]")
    again = page.get_by_role("button", name="別の条件で探し直す", exact=True)
    expect(again).to_be_visible()
    block.get_by_role("button", name="次へ", exact=True).click()
    expect(block.get_by_text("2 / 2ページ").first).to_be_visible()
    again.click()
    expect(block.get_by_text(re.compile(r"(?<!\d)1 / \d+ページ")).first).to_be_visible()


def test_pa02_全選択は選べる行だけ(open_screen):
    page = open_screen("pa-02")
    table = page.get_by_role("table", name="まとめて操作する受注", exact=True)
    boxes = table.locator("tbody input[type=checkbox]")
    expect(boxes.first).to_be_visible()
    blocked = table.locator("tbody input[type=checkbox]:disabled")
    expect(blocked.first).to_be_visible()
    for box in blocked.all():
        reason = box.evaluate(
            "e => (e.getAttribute('aria-describedby') || '').split(/\\s+/)"
            ".map(i => document.getElementById(i)?.textContent || '').join('').trim()")
        assert reason, "選べない理由の文が結ばれていない"
    selectable = boxes.count() - blocked.count()
    assert selectable >= 1
    table.locator("thead").get_by_role("checkbox").check()
    expect(page.get_by_test_id("selected-count")).to_have_text(re.compile(rf"^\s*{selectable}\s*(件)?\s*$"))
    expect(table.locator("tbody input[type=checkbox]:checked")).to_have_count(selectable)


def test_pa18_預託在庫に無い番号は積まずに誤りを出す(open_screen):
    page = open_screen("pa-18")
    field = page.get_by_role("textbox", name="番号を手で入れる")
    expect(field).to_be_visible()
    rows = page.locator("tbody tr").filter(has_not_text="ありません")
    before = rows.count()
    field.fill("9999999999999")
    field.press("Enter")
    expect(page.get_by_role("alert").filter(has_text=re.compile(r"\S")).first).to_be_visible()
    expect(rows).to_have_count(before)
    expect(page.get_by_text("追加しました")).to_have_count(0)
