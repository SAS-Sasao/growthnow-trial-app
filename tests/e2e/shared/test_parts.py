"""部品の振る舞い（約束の「振る舞い」と ui-parts.yaml の parts の決め事）。"""
import datetime
import re

import pytest
from playwright.sync_api import expect

FOCUSED = "e => e === document.activeElement"
INSIDE = "e => e.contains(document.activeElement)"


def button(scope, name, **kw):
    return scope.get_by_role("button", name=name, **kw)


def described_text(field):
    return field.evaluate(
        "e => (e.getAttribute('aria-describedby') || '').split(/\\s+/)"
        ".map(i => document.getElementById(i)?.innerText || '').join(' ').trim()")


def expect_error_below(page, field, text=None):
    expect(field).to_have_attribute("aria-invalid", "true")
    expect(field).to_have_attribute("aria-describedby", re.compile(r"\S"))
    shown = described_text(field)
    assert shown, "aria-describedby の先に文が無い"
    if text:
        assert text in shown
        ids = field.get_attribute("aria-describedby").split()
        message = next(m for m in (page.locator(f'[id="{i}"]') for i in ids) if m.count() and text in m.inner_text())
        assert message.bounding_box()["y"] >= field.bounding_box()["y"] + field.bounding_box()["height"] - 1


def order_list(page):
    """PA-02 の 1 つ目の見本（1 件を選ぶ一覧）の表と、件数と頁送りを含む区画。"""
    table = page.get_by_role("table", name="受注の一覧", exact=True)
    return table, table.locator("xpath=ancestor::*[.//button[normalize-space()='次へ']][1]")


def tab_until(page, script, limit=60):
    for _ in range(limit):
        page.keyboard.press("Tab")
        if page.evaluate(script):
            return True
    return False


# ---- PA-01
def test_pa01_Ctrl_Enterで主_Escで戻る_並びと固定(open_screen, ui):
    page = open_screen("pa-01")
    last = page.get_by_test_id("last-action")
    expect(last).to_have_count(1)
    page.keyboard.press("Control+Enter")
    expect(last).to_have_text(re.compile(r"\S"))
    primary = last.inner_text().strip()
    page.keyboard.press("Escape")
    expect(last).to_have_text(re.compile("戻る"))
    back = last.inner_text().strip()
    assert any(w in back for w in ui["wording"]["back"]), back
    main_button = button(page, primary, exact=True)
    expect(main_button).to_be_visible()
    names = main_button.evaluate(
        """(b, back) => { let box = b.parentElement;
             const list = () => [...box.querySelectorAll('button, a[href]')].map(x => x.innerText.trim());
             while (box && !list().includes(back)) box = box.parentElement;
             return box ? list() : []; }""", back)
    assert names and names[0] == primary and names[-1] == back and len(names) >= 4, names
    bottom = main_button.evaluate(
        """b => { for (let e = b; e; e = e.parentElement)
             if (['fixed', 'sticky'].includes(getComputedStyle(e).position)) return innerHeight - e.getBoundingClientRect().bottom;
             return null; }""")
    assert bottom is not None and abs(bottom) <= 1, bottom
    # 並びの後ろから 2 番目が取り返せない操作。必ず確認の窓を通す
    button(page, names[-2], exact=True).click()
    expect(page.get_by_role("dialog")).to_be_visible()


@pytest.mark.parametrize("side,size,font", [("internal", 24, "小"), ("portal", 44, "携帯")])
def test_pa01_押す所の大きさと字と焦点の枠(open_screen, ui, rgb, side, size, font):
    page = open_screen("pa-01", side)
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


# ---- PA-03
def test_pa03_期間の1押し_Enterで探す_条件を消す(open_screen):
    page = open_screen("pa-03")
    start = page.get_by_label("受注日 から", exact=True)
    end = page.get_by_label("受注日 まで", exact=True)
    expect(start).to_be_visible()
    expect(end).to_be_visible()
    defaults = (start.input_value(), end.input_value())
    today = datetime.date.fromisoformat(page.evaluate("new Date().toLocaleDateString('sv-SE')"))

    def period(name):
        button(page, name, exact=True).click()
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
def lines(page):
    table = page.get_by_role("table", name="受注の明細", exact=True)
    expect(table.locator("tbody tr input").first).to_be_visible()
    return table, table.locator("tbody tr")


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
    button(page, "行を消す").last.click()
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


# ---- PA-05 / PA-06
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
    expect_error_below(page, field, text)


def test_pa06_窓で選ぶと欄へ戻る_Escで閉じる(open_screen):
    page = open_screen("pa-06")
    opener = button(page, "医療機関を探す", exact=True)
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
    opener = button(page, "医療機関を探す", exact=True)
    expect(opener).to_be_visible()
    opener.click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    field = dialog.get_by_role("textbox", name="医療機関コード")
    expect(field).to_be_visible()
    field.fill("該当なしZZZ")
    field.press("Enter")
    expect(dialog.get_by_text(msg("MSG-C10", 対象="医療機関"))).to_be_visible()


# ---- PA-07
def test_pa07_完了は5秒で消え_注意とエラーは閉じるまで残る(open_screen):
    page = open_screen("pa-07")
    warn, error, done = (button(page, f"{w}を出す", exact=True) for w in ("注意", "エラー", "完了"))
    close = button(page, "閉じる", exact=True)
    for trigger in (warn, error, done):
        expect(trigger).to_be_visible()
    base = close.count()
    warn.click()
    expect(close).to_have_count(base + 1)
    error.click()
    expect(close).to_have_count(base + 2)
    done.click()
    toast = page.get_by_role("status").and_(page.get_by_test_id("toast"))
    expect(toast).to_be_visible()
    expect(toast).to_have_count(0, timeout=8000)
    expect(close).to_have_count(base + 2)  # 完了が消える時間を過ぎても残る
    close.last.click()
    expect(close).to_have_count(base + 1)


# ---- PA-08 / PA-12 / PA-13 / PA-14
def test_pa08_続けて2回押しても1回(open_screen):
    page = open_screen("pa-08")
    submit = button(page, "受注を登録", exact=True)
    expect(submit).to_be_visible()
    submit.dblclick()
    expect(page.get_by_test_id("submit-count")).to_have_text("1")


def test_pa12_使えない操作は出ない(open_screen):
    page = open_screen("pa-12")
    expect(page.locator("main button").first).to_be_visible()
    expect(button(page, "承認", exact=True)).to_have_count(0)


@pytest.mark.parametrize("name", ["CSV を出す", "PDF を出す"])
def test_pa13_出力の終わりを知らせる(open_screen, name):
    page = open_screen("pa-13")
    section = page.locator("xpath=//h2[normalize-space()='今の条件で出す']/following-sibling::*[1]")
    export = button(section, name, exact=True)
    expect(export).to_be_visible()
    export.click()
    expect(section.get_by_role("status").filter(has_text="出しました")).to_be_visible()


def test_pa14_見出しとメニュー(open_screen):
    page = open_screen("pa-14")
    header = page.locator("header").filter(has=page.locator("h1"))
    expect(header.locator("h1")).to_have_count(1)
    help_entry = header.get_by_role("link", name="ヘルプ・問合せ窓口").or_(button(header, "ヘルプ・問合せ窓口"))
    expect(help_entry).to_be_visible()
    expect(header).to_contain_text("知らせ")
    menu_link = page.locator('nav[aria-label="メニュー"] a').first
    expect(menu_link).to_be_visible()
    toggle = page.locator("button[aria-expanded]").filter(has_text="メニュー")
    expect(toggle).to_have_attribute("aria-expanded", "true")
    toggle.click()
    expect(toggle).to_have_attribute("aria-expanded", "false")
    expect(menu_link).to_be_hidden()


# ---- PA-15
def test_pa15_必須の文字_範囲の外は欄の下に出す(open_screen):
    page = open_screen("pa-15")
    expect(page.get_by_text("必須").first).to_be_visible()
    number = page.get_by_role("textbox", name="数量").or_(page.get_by_role("spinbutton", name="数量"))
    expect(number).to_be_visible()
    number.fill("10000")
    number.press("Tab")
    expect_error_below(page, number)
    number.fill("9999")
    number.press("Tab")
    expect(number).not_to_have_attribute("aria-invalid", "true")


def test_pa15_パスワードは表示を切り替え_貼り付けできる(new_page, open_screen):
    page = new_page(permissions=["clipboard-read", "clipboard-write"])
    open_screen("pa-15", target=page)
    # 欄の名前には「必須」の印が続く。「表示する」のボタンは入力の欄でないので外れる
    field = page.get_by_label(re.compile("^パスワード")).and_(page.locator("input"))
    expect(field).to_be_visible()
    expect(field).to_have_attribute("autocomplete", re.compile("(current|new)-password"))
    field.evaluate("e => e.setAttribute('data-checked-field', '')")
    field = page.locator("[data-checked-field]")
    page.evaluate("navigator.clipboard.writeText('Paste-1234')")
    field.fill("")
    field.press("Control+v")
    expect(field).to_have_value("Paste-1234")
    button(page, "表示する").click()
    expect(field).to_have_attribute("type", "text")


# ---- PA-17 / PA-18 / PA-20 / PA-21 / PA-22
def test_pa17_件数はリンクで0件は出さない(open_screen):
    page = open_screen("pa-17")
    expect(page.get_by_role("link", name=re.compile(r"\d\s*件")).first).to_be_visible()
    expect(page.locator("main").get_by_text(re.compile(r"(?<![\d,])0\s*件"))).to_have_count(0)


def test_pa18_読み取りと手入力を表に積む(open_screen):
    page = open_screen("pa-18")
    read = button(page, "見本のバーコードを読み取る", exact=True)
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


def test_pa20_ファイル名を出して取り込む(open_screen):
    page = open_screen("pa-20")
    chooser = page.locator("input[type=file]")
    expect(chooser).to_have_count(1)
    chooser.set_input_files({"name": "sample-orders.csv", "mimeType": "text/csv", "buffer": b"code,qty\nH0001,1\n"})
    expect(page.get_by_text("sample-orders.csv").first).to_be_visible()
    button(page, "取り込む", exact=True).click()
    result = page.get_by_role("status").filter(has_text="残")
    for word in ("取り込", "処理", "残"):
        expect(result).to_contain_text(word)
    expect(result).to_contain_text(re.compile(r"\d\s*件"))


def test_pa21_番号と時刻と状況_自動の確認を止める(open_screen):
    page = open_screen("pa-21")
    main = page.locator("main")
    for word in ("番号", "状況", re.compile(r"\d{4}/\d{1,2}/\d{1,2} \d{2}:\d{2}")):
        expect(main).to_contain_text(word)
    stop = button(page, "自動の確認を止める")
    expect(stop).to_be_visible()
    stop.click()


def test_pa22_区画の見出しへ移り_閉じると元の行へ(open_screen):
    page = open_screen("pa-22")
    row = page.get_by_role("table", name="受注の一覧", exact=True).locator("tbody tr").first
    expect(row).to_be_visible()
    row.focus()
    page.keyboard.press("Enter")
    expect(page.locator("h2:focus, h3:focus, h4:focus, [role=heading]:focus")).to_have_count(1)
    button(page, "閉じる", exact=True).first.click()
    expect(row).to_be_focused()
