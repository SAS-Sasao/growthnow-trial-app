"""部品の振る舞い（約束の「振る舞い」と ui-parts.yaml の parts の決め事）。PA の番号の順に並べる。"""
import datetime
import pathlib
import re

import pytest
import yaml
from e2e_shared_kit import button, described_text, expect_field_error, order_list, tab_until
from playwright.sync_api import expect

ROOT = pathlib.Path(__file__).resolve().parents[3]
FOCUSED = "e => e === document.activeElement"
INSIDE = "e => e.contains(document.activeElement)"
SLOW_CODE = "H0009"  # 返事に 0.8 秒かかるコード


def lines(page):
    table = page.get_by_role("table", name="受注の明細", exact=True)
    expect(table.locator("tbody tr input").first).to_be_visible()
    return table, table.locator("tbody tr")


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


# ---- PA-01
KEYS = ["Esc", "F1", "F2", "F3", "F4", "F9"]


def bottom_gap(target):
    """下の端に固定した帯の、画面の下の端からの離れ。固定していなければ None"""
    return target.evaluate(
        """b => { for (let e = b; e; e = e.parentElement)
             if (['fixed', 'sticky'].includes(getComputedStyle(e).position)) return innerHeight - e.getBoundingClientRect().bottom;
             return null; }""")


def bar_names(page):
    """操作の帯のボタンの読み上げの名前を、並びの順に返す"""
    return page.get_by_role("group", name="操作", exact=True).locator("button").evaluate_all(
        "bs => bs.map(b => b.getAttribute('aria-label') || b.innerText.trim())")


def press_main_and_back(page):
    last = page.get_by_test_id("last-action")
    expect(last).to_have_count(1)
    page.keyboard.press("Control+Enter")
    expect(last).to_have_text(re.compile(r"\S"))
    primary = last.inner_text().strip()
    page.keyboard.press("Escape")
    expect(last).to_have_text(re.compile("戻る"))
    return primary, last.inner_text().strip()


def test_pa01_Ctrl_Enterで主_Escで戻る_キーの帯の並びと固定(open_screen, ui):
    page = open_screen("pa-01")
    primary, back = press_main_and_back(page)
    assert any(w in back for w in ui["wording"]["back"]), back
    bar = page.get_by_role("group", name="操作", exact=True)
    assert [k.strip() for k in bar.locator("button kbd").all_inner_texts()] == KEYS
    main_button = button(page, primary)
    expect(main_button).to_be_visible()
    names = bar_names(page)
    # Esc が先頭、F9 が最後。ほかの操作は F4 と F9 の間（PA-01）。帯の戻るは短い名前で、行き先は上の帯のボタンが言う
    expect(button(page.locator("header"), back)).to_be_visible()
    assert names[0] == "戻る" and names[-1] == primary and len(names) >= 8, names
    gap = bottom_gap(main_button)
    assert gap is not None and abs(gap) <= 1, gap
    # F9 の左が取り返せない操作。必ず確認の窓を通す
    button(page, names[-2]).click()
    expect(page.get_by_role("alertdialog")).to_be_visible()


def test_pa01_医療機関向けはボタンの帯_主が先頭で戻るは上の帯(open_screen):
    page = open_screen("pa-01", "portal")
    primary, back = press_main_and_back(page)
    expect(page.locator("main kbd")).to_have_count(0)
    names = bar_names(page)
    assert names[0] == primary and back not in names and len(names) >= 3, names
    expect(button(page.locator("header"), back)).to_be_visible()
    gap = bottom_gap(button(page, primary))
    assert gap is not None and abs(gap) <= 1, gap
    button(page, names[-1]).click()
    expect(page.get_by_role("alertdialog")).to_be_visible()


@pytest.mark.parametrize("name,label", [("pt-01", "受注一覧の CSV を出す"), ("pt-05", "CSV で出す")])
@pytest.mark.parametrize("width", [1366, 1278])
def test_pa01_出力のボタンは帯の右の端で_案内の文は出さない(page, open_screen, name, label, width):
    page.set_viewport_size({"width": width, "height": 633})
    open_screen(name)
    bar = page.get_by_role("group", name="操作", exact=True)
    output = button(bar, label)
    expect(output).to_be_visible()
    assert bar_names(page)[-1] == label, bar_names(page)          # F9 より右
    right = bar.evaluate("e => e.getBoundingClientRect().right - parseFloat(getComputedStyle(e).paddingRight)")
    box = output.bounding_box()
    assert abs(box["x"] + box["width"] - right) <= 1, (box, right)
    key = bar.locator("button:has(kbd)").last.bounding_box()
    assert abs(key["y"] - box["y"]) <= 1 and key["x"] + key["width"] < box["x"], (key, box)     # 1 行に並ぶ
    expect(bar.get_by_text(re.compile("Ctrl\\+Enter"))).to_have_count(0)


@pytest.mark.parametrize("side,width,size,font", [
    ("internal", 1280, 24, "小"), ("portal", 1280, 24, "小"), ("internal", 390, 44, "携帯"), ("portal", 390, 44, "携帯")])
def test_pa01_押す所の大きさと字と焦点の枠(page, open_screen, ui, rgb, side, width, size, font):
    page.set_viewport_size({"width": width, "height": 844})
    open_screen("pa-01", side)
    buttons = page.locator("main button:visible, footer button:visible")
    expect(buttons.first).to_be_visible()
    for box in [b.bounding_box() for b in buttons.all()]:
        assert box["height"] >= size and box["width"] >= size, box
    expected = f"{ui['tokens']['font']['base'][font]['$value']['value']}px"
    expect(page.locator("body")).to_have_css("font-size", expected)
    assert tab_until(page, "document.activeElement.tagName === 'BUTTON'")
    focused = page.locator("button:focus")
    expect(focused).to_have_css("outline-width", "2px")
    expect(focused).to_have_css("outline-offset", "2px")
    expect(focused).to_have_css("outline-color", rgb("焦点の枠"))


# ---- PA-02
def test_pa02_見出しと頁送り(open_screen):
    page = open_screen("pa-02")
    table, block = order_list(page)
    heads = table.locator("thead th")
    expect(heads.first).to_be_visible()
    assert heads.evaluate_all("hs => hs.every(h => h.getAttribute('scope') === 'col')")
    rows = table.locator("tbody tr")
    expect(rows).to_have_count(50)
    expect(block.get_by_text("53件").first).to_be_visible()
    expect(block.get_by_text("1 / 2ページ").first).to_be_visible()
    expect(button(block, "前へ")).to_be_visible()
    button(block, "次へ").click()
    expect(block.get_by_text("2 / 2ページ").first).to_be_visible()
    expect(rows).to_have_count(3)
    button(block, "前へ").click()
    expect(rows).to_have_count(50)


def test_pa02_並べ替えは受注日だけ_金額は右寄せ(open_screen):
    page = open_screen("pa-02")
    table, _ = order_list(page)
    sortable = table.locator("thead th:has(button:not([role=separator]))")
    expect(sortable).to_have_count(1)
    expect(sortable).to_contain_text("受注日")
    sortable.locator("button:not([role=separator])").click()
    expect(sortable).to_have_attribute("aria-sort", re.compile("^(ascending|descending)$"))
    first = sortable.get_attribute("aria-sort")
    sortable.locator("button:not([role=separator])").click()
    expect(sortable).to_have_attribute("aria-sort", "descending" if first == "ascending" else "ascending")
    heads = table.locator("thead th").all_inner_texts()
    money = next((i for i, t in enumerate(heads) if "金額" in t), None)
    assert money is not None, heads
    align = table.locator("tbody tr").first.locator("th, td").nth(money).evaluate("e => getComputedStyle(e).textAlign")
    assert align in ("right", "end")


def test_pa02_行はTabで当たりEnterで選ぶ_列の幅を矢印で変える(open_screen):
    page = open_screen("pa-02")
    table, _ = order_list(page)
    row = table.locator("tbody tr").first
    expect(row).to_be_visible()
    assert tab_until(page, "!!document.activeElement.closest('tbody tr')")
    page.keyboard.press("Enter")
    expect(row).to_have_attribute("aria-selected", "true")
    handle = table.locator("thead [role=separator]").first
    expect(handle).to_be_visible()
    head = table.locator("thead th:has([role=separator])").first
    before = head.bounding_box()["width"]
    handle.focus()
    for _ in range(3):
        page.keyboard.press("ArrowRight")
    assert head.bounding_box()["width"] > before


def test_pa02_別の条件で探し直すと1ページ目に戻る(open_screen):
    page = open_screen("pa-02")
    _, block = order_list(page)
    again = button(page, "別の条件で探し直す")
    expect(again).to_be_visible()
    button(block, "次へ").click()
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


def test_pa02_選べない理由のidは表ごとに違う(open_screen):
    page = open_screen("pa-02")
    second = page.get_by_role("table", name="まとめて操作する受注（控え）", exact=True)
    expect(second.locator("tbody input[type=checkbox]:disabled").first).to_be_visible()
    ids = page.evaluate("[...document.querySelectorAll('[id]')].map(e => e.id)")
    assert sorted({i for i in ids if ids.count(i) > 1}) == []


@pytest.mark.parametrize("side", ["internal", "portal"])
@pytest.mark.parametrize("caption", ["受注の一覧", "まとめて操作する受注"])
def test_pa02_390pxで横に送っても番号の列は左に固定(page, open_screen, caption, side):
    page.set_viewport_size({"width": 390, "height": 844})
    open_screen("pa-02", side)
    table = page.get_by_role("table", name=caption, exact=True)
    expect(table.locator("tbody tr").first).to_be_visible()
    number_head = table.locator("thead th").filter(has_text="受注番号")
    index = number_head.evaluate("th => th.cellIndex")
    number_cell = table.locator("tbody tr").first.locator("td").nth(index)
    other_head = table.locator("thead th").nth(index + 1)
    frame = table.locator("xpath=..")
    frame.scroll_into_view_if_needed()
    cells = (number_head, number_cell, other_head)
    before = [c.bounding_box()["x"] for c in cells]
    assert frame.evaluate("e => { e.scrollLeft = 200; return e.scrollLeft; }") > 0, "表の中が横に送れない"
    after = [c.bounding_box()["x"] for c in cells]
    assert after[2] < before[2], "ほかの列が動いていない"
    assert after[:2] == pytest.approx(before[:2], abs=1), "番号の列が固定されていない"
    # 固定した列の上に、送った列が重ならない
    for cell in (number_head, number_cell):
        assert cell.evaluate(
            "c => { const r = c.getBoundingClientRect();"
            " return c.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)); }")


# ---- PA-03
def test_pa03_数の範囲の入れ方の例を欄に結ぶ(open_screen):
    page = open_screen("pa-03")
    field = page.get_by_role("textbox", name=re.compile("入金額")).or_(
        page.get_by_role("spinbutton", name=re.compile("入金額"))).first
    expect(field).to_be_visible()
    assert "例: 10000" in described_text(field)


def test_pa03_探すは主な操作の画面でも塗らない(open_screen):
    page = open_screen("pa-03")
    search, clear = (button(page.get_by_role("search").first, name) for name in ("探す", "条件を消す"))
    expect(search).to_have_attribute("aria-keyshortcuts", "Control+Enter")          # 主な操作が「探す」の見本
    look = "e => { const s = getComputedStyle(e); return [s.backgroundColor, s.color, s.borderColor] }"
    assert search.evaluate(look) == clear.evaluate(look)


def test_pa03_期間の1押し_Enterで探す_条件を消す(open_screen):
    page = open_screen("pa-03")
    start = page.get_by_label("受注日 から", exact=True)
    end = page.get_by_label("受注日 まで", exact=True)
    expect(start).to_be_visible()
    expect(end).to_be_visible()
    defaults = (start.input_value(), end.input_value())
    today = datetime.date.fromisoformat(page.evaluate("new Date().toLocaleDateString('sv-SE')"))

    def period(name):
        button(page, name).click()
        expect(start).not_to_have_value("")
        return tuple(datetime.date(*map(int, re.split(r"[-/]", f.input_value()))) for f in (start, end))

    assert period("今日") == (today, today)
    a, b = period("今週")
    assert a <= today <= b and (b - a).days <= 6
    a, b = period("今月")
    assert a == today.replace(day=1) and today <= b and b.month == today.month
    count = page.get_by_test_id("search-count")
    expect(count).to_have_text(re.compile(r"^\d+$"))
    before = int(count.inner_text())
    start.press("Enter")
    expect(count).to_have_text(str(before + 1))
    button(page, "条件を消す").click()
    expect(start).to_have_value(defaults[0])
    expect(end).to_have_value(defaults[1])


# ---- PA-04
def test_pa04_矢印で隣の行_Enterで行を足し上限5行_行を消す(open_screen):
    page = open_screen("pa-04")
    table, rows = lines(page)
    count = rows.count()
    assert 2 <= count < 5, count
    cell = "() => { const c = document.activeElement.closest('td, th'); return c && [c.parentElement.sectionRowIndex, c.cellIndex]; }"
    rows.nth(0).locator("input").first.focus()
    row, column = page.evaluate(cell)
    page.keyboard.press("ArrowDown")
    assert page.evaluate(cell) == [row + 1, column]
    page.keyboard.press("ArrowUp")
    assert page.evaluate(cell) == [row, column]
    rows.nth(count - 1).locator("input").first.focus()
    page.keyboard.press("Enter")
    expect(rows).to_have_count(count + 1)
    for _ in range(5):
        rows.last.locator("input").first.focus()
        page.keyboard.press("Enter")
    expect(rows).to_have_count(5)
    button(page, "行を消す", exact=False).last.click()
    expect(rows).to_have_count(4)


def test_pa04_合計は二重の罫線_Tabで表の外へ抜ける(open_screen):
    page = open_screen("pa-04")
    table, rows = lines(page)
    total = table.locator("tr").filter(has_text="合計").last
    expect(total).to_be_visible()
    styles = total.evaluate("r => [r, r.parentElement, ...r.children].map(e => getComputedStyle(e).borderTopStyle)")
    assert "double" in styles
    rows.last.locator("input").last.focus()
    assert tab_until(page, "!document.activeElement.closest('table')", limit=15)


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


def test_pa04_数でない値の誤りの文は1つ(open_screen):
    page = open_screen("pa-04")
    _, rows = lines(page)
    row = rows.first
    field = row.get_by_label("数量").first
    field.fill("abc")
    field.blur()
    expect(field).to_have_attribute("aria-invalid", "true")
    described = [page.locator(f'[id="{i}"]').inner_text().strip()
                 for i in (field.get_attribute("aria-describedby") or "").split()]
    assert len([t for t in described if t]) == 1, described
    expect(row.get_by_text(re.compile("ください。$"))).to_have_count(1)


# ---- PA-05
def test_pa05_欄が消えた後の返事は使わない(page, open_screen):
    page.clock.install()
    open_screen("pa-05")
    field, resolved = code_field(page)
    remove = button(page, "欄を消す")
    expect(remove).to_be_visible()
    enter(field, SLOW_CODE)
    remove.click()
    expect(field).to_have_count(0)
    page.clock.run_for(1500)
    expect(resolved).to_have_text("なし")


def test_pa05_登録を押すと触っていない空の欄に必須の文を1つ出す(open_screen):
    page = open_screen("pa-05")
    field, _ = code_field(page)
    submit = button(page, "登録を押したとき")
    expect(submit).to_be_visible()
    text = "医療機関コードを入れてください。"
    expect(page.get_by_text(text)).to_have_count(0)
    submit.click()
    expect(page.get_by_text(text)).to_have_count(1)
    expect_field_error(page, field, text)


def test_pa05_コードから名前を引く_無ければ欄の下に出す(open_screen, msg):
    page = open_screen("pa-05")
    field = page.get_by_role("textbox", name="医療機関コード", exact=True)
    expect(field).to_be_visible()
    field.fill("H0001")
    field.press("Enter")
    expect(page.locator("[aria-live], [role=status], output").filter(has_text="架空中央病院").first).to_be_visible()
    field.fill("X9999")
    field.press("Enter")
    text = msg("MSG-C22", 対象="医療機関")
    expect(page.get_by_text(text).first).to_be_visible()
    expect_field_error(page, field, text)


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
    expect_field_error(page, field, msg("MSG-C06"))
    expect(resolved).to_have_text("なし")


# ---- PA-06
def test_pa06_窓で選ぶと欄へ戻る_Escで閉じる(open_screen):
    page = open_screen("pa-06")
    opener = button(page, "医療機関を探す")
    expect(opener).to_be_visible()
    field = page.get_by_role("textbox", name="医療機関コード", exact=True)
    opener.click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    assert dialog.evaluate(INSIDE)
    choice = dialog.get_by_role("row").filter(has_text="H0001").first
    expect(choice).to_be_visible()
    choice.click()
    expect(dialog).to_be_hidden()
    expect(field).to_have_value("H0001")
    expect(field).to_be_focused()
    opener.click()
    expect(dialog).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    assert field.evaluate(FOCUSED) or opener.evaluate(FOCUSED)


def test_pa06_窓の中の0件(open_screen, msg):
    page = open_screen("pa-06")
    opener = button(page, "医療機関を探す")
    expect(opener).to_be_visible()
    opener.click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    field = dialog.get_by_role("textbox", name="医療機関コード")
    expect(field).to_be_visible()
    field.fill("該当なしZZZ")
    field.press("Enter")
    expect(dialog.get_by_text(msg("MSG-C10", 対象="医療機関"))).to_be_visible()


def test_pa06_小窓の表がページ送りでつながり探し直すと1ページ目(open_screen):
    page = open_screen("pa-06")
    opener = button(page, "請求先の小窓を開く")
    expect(opener).to_be_visible()
    opener.click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    rows = dialog.locator("tbody tr")
    expect(dialog.get_by_text("53件").first).to_be_visible()
    expect(rows).to_have_count(50)
    button(dialog, "次へ").click()
    expect(dialog.get_by_text("2 / 2ページ").first).to_be_visible()
    expect(rows).to_have_count(3)
    button(dialog, "探す").click()
    expect(dialog.get_by_text("1 / 2ページ").first).to_be_visible()
    expect(rows).to_have_count(50)


# ---- PA-07
def test_pa07_その場の知らせは_記号と文字を並べて残る(open_screen, msg):
    page = open_screen("pa-07")
    shown = page.get_by_role("status").filter(has_text=msg("MSG-C24"))
    wrong = page.get_by_role("alert").filter(has_text=msg("MSG-C09"))
    expect(shown).to_contain_text("○ 情報")
    expect(wrong).to_contain_text("✕ エラー")
    page.wait_for_timeout(6000)
    expect(shown).to_be_visible()                 # 時間がたつと消える知らせは使わない（DC-205）
    expect(wrong).to_be_visible()
    expect(page.get_by_test_id("toast")).to_have_count(0)


# ---- PA-08
def test_pa08_続けて2回押しても1回(open_screen):
    page = open_screen("pa-08")
    submit = button(page, "受注を登録")
    expect(submit).to_be_visible()
    submit.dblclick()
    expect(page.get_by_test_id("submit-count")).to_have_text("1")


# ---- PA-12
def test_pa12_使えない操作は出ない(open_screen):
    page = open_screen("pa-12")
    expect(page.locator("main button").first).to_be_visible()
    expect(button(page, "承認")).to_have_count(0)


# ---- PA-13
@pytest.mark.parametrize("name", ["CSV を出す", "PDF を出す"])
def test_pa13_出力の終わりを知らせる(open_screen, name):
    page = open_screen("pa-13")
    section = page.locator("xpath=//h2[normalize-space()='今の条件で出す']/following-sibling::*[1]")
    export = button(section, name)
    expect(export).to_be_visible()
    export.click()
    expect(section.get_by_role("status").filter(has_text="出しました")).to_be_visible()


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


# ---- PA-14
def test_pa14_上の帯の並びとヘルプの入口(open_screen):
    page = open_screen("pa-14")
    header = page.locator("header").filter(has=page.locator("h1"))
    expect(header.locator("h1")).to_have_count(1)
    back = header.get_by_role("button")
    expect(back).to_have_count(1)
    help_entry = header.get_by_role("link", name="ヘルプ・問合せ窓口", exact=True)
    expect(help_entry).to_be_visible()
    expect(help_entry).to_have_attribute("target", "_blank")
    expect(header).to_contain_text("知らせ")
    expect(header).to_contain_text("営業事務")
    places = [e.bounding_box()["x"] for e in (back, header.locator("h1"), help_entry)]
    assert places == sorted(places), places        # 左から、戻る・画面の名前・ヘルプ
    box = header.bounding_box()
    assert box["y"] == 0 and box["height"] == 44, box
    # 左の縦のメニューと「メニューを開く」は置かない（PA-14）
    expect(page.locator('nav[aria-label="メニュー"]')).to_have_count(0)
    expect(page.locator("button[aria-expanded]").filter(has_text="メニュー")).to_have_count(0)


def test_pa14_ログインの期限切れはC06とログインに戻るを出す(open_screen, msg):
    page = open_screen("pa-14")
    expired = button(page, "ログインの期限切れを受けたとき")
    expect(expired).to_be_visible()
    expired.click()
    expect(page.get_by_text(msg("MSG-C06")).first).to_be_visible()
    expect(page.get_by_role("link", name="ログインに戻る").first).to_be_visible()


# ---- PA-15
def test_pa15_必須の選ぶ欄は選んでください_入れる欄は入れてください(open_screen):
    page = open_screen("pa-15")
    button(page, "登録を押したとき").click()
    expect_field_error(page, page.get_by_label(re.compile("^物流センター")), "物流センターを選んでください。")
    expect_field_error(page, page.get_by_label(re.compile("^納品希望日")), "納品希望日を入れてください。")


def test_pa15_英字で終わる名前の後は空ける(open_screen):
    page = open_screen("entry-form")
    field = page.get_by_role("textbox", name="ログイン ID")
    field.focus()
    field.press("Tab")
    expect_field_error(page, field, "ログイン ID を入れてください。")


def test_pa15_必須の文字_範囲の外は欄の下に出す(open_screen):
    page = open_screen("pa-15")
    expect(page.get_by_text("必須").first).to_be_visible()
    number = page.get_by_role("textbox", name="数量").or_(page.get_by_role("spinbutton", name="数量"))
    expect(number).to_be_visible()
    number.fill("10000")
    number.press("Tab")
    expect_field_error(page, number)
    number.fill("9999")
    number.press("Tab")
    expect(number).not_to_have_attribute("aria-invalid", "true")


def test_pa15_パスワードは表示を切り替え_貼り付けできる(new_page, open_screen):
    page = new_page(permissions=["clipboard-read", "clipboard-write"])
    open_screen("pa-15", target=page)
    # 欄の名前には「必須」の印が続く。「表示」のボタンは入力の欄でないので外れる
    field = page.get_by_label(re.compile("^パスワード")).and_(page.locator("input"))
    expect(field).to_be_visible()
    expect(field).to_have_attribute("autocomplete", re.compile("(current|new)-password"))
    field.evaluate("e => e.setAttribute('data-checked-field', '')")
    field = page.locator("[data-checked-field]")
    page.evaluate("navigator.clipboard.writeText('Paste-1234')")
    field.fill("")
    field.press("Control+v")
    expect(field).to_have_value("Paste-1234")
    button(page, "パスワードを表示").click()  # 目のアイコン（PA-26）
    expect(field).to_have_attribute("type", "text")
    button(page, "パスワードを隠す").click()
    expect(field).to_have_attribute("type", "password")


def test_pa15_納品希望日が下限より前なら欄の下に出す(open_screen):
    page = open_screen("pa-15")
    field = page.get_by_label("納品希望日").first
    expect(field).to_be_visible()
    field.fill("2026-11-30")
    field.blur()
    expect_field_error(page, field, "2026/12/1 以降")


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


# ---- PA-17
def test_pa17_件数はリンクで0件は出さない(open_screen):
    page = open_screen("pa-17")
    expect(page.get_by_role("link", name=re.compile(r"\d\s*件")).first).to_be_visible()
    expect(page.locator("main").get_by_text(re.compile(r"(?<![\d,])0\s*件"))).to_have_count(0)


# ---- PA-18
def test_pa18_読み取りと手入力を表に積む(open_screen):
    page = open_screen("pa-18")
    read = button(page, "見本のバーコードを読み取る")
    expect(read).to_be_visible()
    rows = page.locator("tbody tr").filter(has_not_text="ありません")
    before = rows.count()
    read.click()
    expect(rows).to_have_count(before + 1)
    field = page.get_by_role("textbox", name="番号を手で入れる")
    expect(field).to_be_visible()
    field.fill("04912345678904")
    field.press("Enter")
    expect(rows).to_have_count(before + 2)
    expect(rows.filter(has_text="手入力")).to_have_count(1)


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


def second_reader(page):
    """PA-18 の 2 つ目の区画（文言と知らせを替える）。"""
    expect(button(page, "番号を追加")).to_be_visible()  # 1 つ目の区画は既定の文言
    group = page.get_by_role("group", name="文言と知らせを替える", exact=True)
    expect(group).to_be_visible()
    return group, group.get_by_role("textbox"), button(group, "番号を確認")


@pytest.mark.parametrize("code,message_id", [("1111111111111", None), ("2222222222222", "MSG-C06")],
                         ids=["追加できない返事", "例外"])
def test_pa18_追加できないときは渡した種類と文で知らせる(open_screen, msg, code, message_id):
    page = open_screen("pa-18")
    group, field, check = second_reader(page)
    text = msg(message_id) if message_id else "50 行まで読み取れます。"
    rows = group.locator("tbody tr").filter(has_not_text="ありません")
    before = rows.count()
    field.fill(code)
    check.click()
    expect(group.get_by_text(text)).to_be_visible()
    notice = group.locator("[role=alert], [role=status]").filter(has_text=text)
    expect(notice).to_contain_text("注意")
    expect(rows).to_have_count(before)


def test_pa18_結果の表の残りの列は右寄せ(open_screen):
    page = open_screen("pa-18")
    group, field, check = second_reader(page)
    field.fill("04912345678904")
    check.click()
    table = group.get_by_role("table")
    expect(table.locator("tbody tr").first).to_be_visible()
    heads = table.locator("thead th").all_inner_texts()
    column = next((i for i, t in enumerate(heads) if "残り" in t), None)
    assert column is not None, heads
    cell = table.locator("tbody tr").first.locator("th, td").nth(column)
    assert cell.evaluate("e => getComputedStyle(e).textAlign") in ("right", "end")


# ---- PT-11（PA-22 の区画の中の明細）
def test_pt11_明細の数量は右寄せ(open_screen):
    page = open_screen("pt-11")
    order = page.locator("tbody tr").first
    expect(order).to_be_visible()
    order.click()
    table = page.get_by_role("table").filter(has_text="受信商品コード")
    expect(table).to_be_visible()
    heads = table.locator("thead th").all_inner_texts()
    column = next(i for i, t in enumerate(heads) if "数量" in t)
    cell = table.locator("tbody tr").first.locator("th, td").nth(column)
    assert cell.evaluate("e => getComputedStyle(e).textAlign") in ("right", "end")


# ---- PA-20
def test_pa20_ファイル名を出して取り込む(open_screen):
    page = open_screen("pa-20")
    chooser = page.locator("input[type=file]")
    expect(chooser).to_have_count(1)
    chooser.set_input_files({"name": "sample-orders.csv", "mimeType": "text/csv", "buffer": b"code,qty\nH0001,1\n"})
    expect(page.get_by_text("sample-orders.csv").first).to_be_visible()
    button(page, "取り込む").click()
    result = page.get_by_role("status").filter(has_text="残")
    for word in ("取り込", "処理", "残"):
        expect(result).to_contain_text(word)
    expect(result).to_contain_text(re.compile(r"\d\s*件"))


# ---- PA-21
def test_pa21_番号と時刻と状況_自動の確認を止める(open_screen):
    page = open_screen("pa-21")
    main = page.locator("main")
    for word in ("番号", "状況", re.compile(r"\d{4}/\d{1,2}/\d{1,2} \d{2}:\d{2}")):
        expect(main).to_contain_text(word)
    stop = button(page, "自動の確認を止める")
    expect(stop).to_be_visible()
    stop.click()


# ---- PA-22
def test_pa22_区画の見出しへ移り_閉じると元の行へ(open_screen):
    page = open_screen("pa-22")
    row = page.get_by_role("table", name="受注の一覧", exact=True).locator("tbody tr").first
    expect(row).to_be_visible()
    row.focus()
    page.keyboard.press("Enter")
    expect(page.locator("h2:focus, h3:focus, h4:focus, [role=heading]:focus")).to_have_count(1)
    button(page, "閉じる").first.click()
    expect(row).to_be_focused()


# ---- PA-25
def test_pa25_役割を2つ持つ人のよく使う機能は重ならず_準備中は出ない(open_screen):
    page = open_screen("pa-25")
    links = page.get_by_role("region", name="よく使う機能", exact=True).get_by_role("link")
    expect(links).to_have_text(["受注検索・一覧", "受注登録"])
