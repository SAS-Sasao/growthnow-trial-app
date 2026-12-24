"""状態の見本（state-*）・画面の型（PT）・部品の見本の一覧・幅と配色。"""
import re

import pytest
from e2e_shared_kit import UI, button, described_text
from playwright.sync_api import expect

PARTS = [p["id"].lower() for p in UI["parts"] if p.get("status") != "廃止"]
PATTERNS = [p["id"].lower() for p in UI["patterns"] if p.get("status") != "廃止"]
STATES = [f"state-{n}" for n in ("empty", "limit", "loading", "error", "confirm", "conflict", "disabled")]
SCREENS = ["tokens", "formats", "messages", "statuses", *PARTS, *PATTERNS, *STATES]
SIDES = ["internal", "portal"]


# ---- 状態
def test_state_empty(open_screen, msg):
    page = open_screen("state-empty")
    expect(page.get_by_text(msg("MSG-C10", 対象="受注"))).to_be_visible()


def test_state_limit(open_screen, msg):
    page = open_screen("state-limit")
    expect(page.get_by_text(msg("MSG-C08", 対象="受注", 上限="1,000"))).to_be_visible()


def test_state_loading(open_screen):
    page = open_screen("state-loading")
    expect(page.get_by_test_id("skeleton")).to_be_visible()
    expect(page.locator('[aria-busy="true"]').first).to_be_visible()
    expect(page.get_by_role("status").filter(has_text="読み込み中").first).to_be_attached()


def test_state_error(open_screen, msg):
    page = open_screen("state-error")
    expect(page.get_by_role("alert").filter(has_text=msg("MSG-C17"))).to_be_visible()
    field = page.locator('[aria-invalid="true"]').first
    expect(field).to_be_visible()
    expect(field).to_have_attribute("aria-describedby", re.compile(r"\S"))
    error = page.locator(f'[id="{field.get_attribute("aria-describedby").split()[-1]}"]')
    expect(error).to_be_visible()
    expect(error).to_have_text(re.compile(r"\S"))
    assert error.bounding_box()["y"] >= field.bounding_box()["y"] + field.bounding_box()["height"] - 1


def test_state_confirm(open_screen, msg):
    page = open_screen("state-confirm")
    opener = page.get_by_role("button", name="受注を取り消す", exact=True)
    expect(opener).to_have_count(1)
    opener.click()
    dialog = page.locator("dialog[open]")
    expect(dialog).to_be_visible()
    expect(page.get_by_role("dialog")).to_be_visible()
    expect(dialog).to_contain_text(msg("MSG-C11", 対象="受注", 番号="000000000120"))
    keep = dialog.get_by_role("button", name="取り消さない", exact=True)
    expect(keep).to_be_focused()
    expect(dialog.get_by_role("button", name="受注を取り消す", exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(opener).to_be_focused()


def test_state_conflict(open_screen, msg):
    page = open_screen("state-conflict")
    expect(page.get_by_text(msg("MSG-C01"))).to_be_visible()
    note = page.get_by_role("textbox", name="備考")
    reload = page.get_by_role("button", name="読み直す")
    expect(note).to_be_visible()
    expect(reload).to_be_visible()
    note.fill("午後の便で届ける")
    reload.click()
    expect(note).to_have_value("午後の便で届ける")


def test_state_disabled(open_screen):
    page = open_screen("state-disabled")
    target = page.locator('button[aria-disabled="true"]').first
    expect(target).to_be_visible()
    target.focus()
    expect(target).to_be_focused()
    reason = described_text(target)
    assert reason, "押せない理由の文が結ばれていない"
    expect(page.get_by_test_id("submit-count")).to_have_text("0")
    target.click(force=True)
    target.press("Enter")
    target.press("Space")
    expect(page.get_by_test_id("submit-count")).to_have_text("0")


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


def test_上限を超えた一覧は注意と表の両方を出す(open_screen, ui):
    page = open_screen("state-limit-rows")
    text = next(m["text"] for m in ui["messages"] if m["id"] == "MSG-C08")
    pattern = re.escape(text).replace(re.escape("{対象}"), ".+").replace(re.escape("{上限}"), "1,000")
    expect(page.get_by_text(re.compile(pattern)).first).to_be_visible()
    expect(page.get_by_role("table").first.locator("tbody tr").first).to_be_visible()


# ---- 入口と一覧
@pytest.mark.parametrize("side", SIDES)
def test_入口から一覧へ行き全部の見本へのリンクがある(page, urls, side):
    page.goto(urls[side] + "/")
    entry = page.get_by_role("link", name="部品の見本")
    expect(entry).to_be_visible()
    entry.click()
    expect(page).to_have_url(re.compile(r"/catalog/?$"))
    expect(page.locator("html")).to_have_attribute("data-side", side)
    expect(page.locator("h1")).to_have_count(1)
    for name in SCREENS:
        expect(page.locator(f'a[href$="/catalog/{name}"]')).to_have_count(1)
    page.locator('a[href$="/catalog/pa-01"]').click()
    expect(page).to_have_url(re.compile(r"/catalog/pa-01$"))
    expect(page.locator("h1")).to_have_count(1)


# ---- 全部の画面: 開ける・名前・幅・動き
OVERFLOW = "document.documentElement.scrollWidth - document.documentElement.clientWidth"
SLOW = """() => [...document.querySelectorAll('*')].flatMap(e => { const s = getComputedStyle(e);
    const long = v => v.split(',').some(t => parseFloat(t) * (t.trim().endsWith('ms') ? 1 : 1000) > 150);
    return long(s.transitionDuration) || (s.animationName !== 'none' && long(s.animationDuration)) ? [e.outerHTML.slice(0, 80)] : []; })"""


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("name", ["", *SCREENS, "state-first-password", "state-first-password-help", "state-limit-rows"],
                         ids=lambda n: n or "index")
def test_開けて横送りが無い(page, open_screen, name, side):
    open_screen(name, side)
    heading = page.locator("h1").inner_text().strip()
    assert heading and heading in page.title()
    if name.startswith("pt-"):
        expect(page.locator(f'[data-pattern="{name.upper()}"]')).to_have_count(1)
    assert page.evaluate(SLOW) == []
    assert page.evaluate(OVERFLOW) <= 0, "1280px で横送り"
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate(OVERFLOW) <= 0, "390px で横送り"


@pytest.mark.parametrize("name", ["tokens", "pa-02", "pa-15"])
@pytest.mark.parametrize("side", SIDES)
def test_端末がダークでも地と文字の色はtokensのまま(new_page, open_screen, rgb, side, name):
    page = new_page(color_scheme="dark")
    open_screen(name, side, target=page)
    expect(page.locator("body")).to_have_css("color", rgb("文字"))
    background = page.evaluate(
        "[document.body, document.documentElement].map(e => getComputedStyle(e).backgroundColor)"
        ".find(c => c !== 'rgba(0, 0, 0, 0)')")
    assert background == rgb("地")
    assert page.evaluate("getComputedStyle(document.documentElement).colorScheme") == "light"
