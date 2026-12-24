"""共通部品の見本（/catalog）を通す確かめの共有の fixture。

宛先は WEB_INTERNAL_URL・WEB_PORTAL_URL。つながらないときは飛ばさず落ちる。
ブラウザは module で 1 つ、画面（context と page）はテストごと。
"""
import os
import pathlib
import re
import sys

import pytest
import yaml
from playwright.sync_api import expect, sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[3]
URLS = {
    "internal": os.environ.get("WEB_INTERNAL_URL", "http://127.0.0.1:15173").rstrip("/"),
    "portal": os.environ.get("WEB_PORTAL_URL", "http://127.0.0.1:15174").rstrip("/"),
}
expect.set_options(timeout=5000)
UI = yaml.safe_load((ROOT / "docs/02-design/02-screens/ui-parts.yaml").read_text(encoding="utf-8"))
# このファイルの補助を、テストから import できる名前にする（conftest の名前は tests/conftest.py と重なる）
sys.modules["e2e_shared_kit"] = sys.modules[__name__]


def button(scope, name, exact=True, **kw):
    return scope.get_by_role("button", name=name, exact=exact, **kw)


def described_text(field):
    """欄の aria-describedby が指す、出ている文。"""
    return field.evaluate(
        "e => (e.getAttribute('aria-describedby') || '').split(/\\s+/)"
        ".map(i => document.getElementById(i)?.innerText || '').join(' ').trim()")


def expect_field_error(page, field, text=None):
    """欄が aria-invalid で、aria-describedby が誤りの文を指す。指した文を返す。

    text を渡すと、その文を指し、欄の下に出ることも見る。
    """
    expect(field).to_have_attribute("aria-invalid", "true")
    expect(field).to_have_attribute("aria-describedby", re.compile(r"\S"))
    found = []
    for i in field.get_attribute("aria-describedby").split():
        element = page.locator(f'[id="{i}"]')
        shown = element.inner_text().strip() if element.count() else ""
        if shown and (text is None or text in shown):
            found.append((element, shown))
    assert found, f"aria-describedby の先に期待の文が無い: {described_text(field)!r}"
    element, shown = found[-1]
    if text is not None:
        assert element.bounding_box()["y"] >= field.bounding_box()["y"] + field.bounding_box()["height"] - 1
    return shown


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


@pytest.fixture(scope="session")
def ui():
    return UI


@pytest.fixture(scope="session")
def msg(ui):
    """共通メッセージの文。差し込みは {項目名}。"""
    texts = {m["id"]: m["text"] for m in ui["messages"]}

    def fill(message_id, **values):
        text = texts[message_id]
        for key, value in values.items():
            text = text.replace("{" + key + "}", value)
        assert "{" not in text, f"{message_id} の差し込みが足りない: {text}"
        return text

    return fill


@pytest.fixture(scope="session")
def rgb(ui):
    """役割の色を、ブラウザが返す rgb(…) の形にする。"""
    color = ui["tokens"]["color"]

    def of(role):
        value = color["base"][color["role"][role]["$value"].strip("{}").split(".")[-1]]["$value"]
        return "rgb(%d, %d, %d)" % tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))

    return of


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        chromium = p.chromium.launch()
        yield chromium
        chromium.close()


@pytest.fixture
def new_page(browser):
    contexts = []

    def make(**options):
        options = {"viewport": {"width": 1280, "height": 800}, "timezone_id": "Asia/Tokyo", "locale": "ja-JP", **options}
        context = browser.new_context(**options)
        contexts.append(context)
        context.set_default_timeout(5000)
        context.set_default_navigation_timeout(20000)
        return context.new_page()

    yield make
    for context in contexts:
        context.close()


@pytest.fixture
def page(new_page):
    return new_page()


@pytest.fixture
def open_screen(page):
    """見本の 1 画面を開く。画面がまだ無ければここで AssertionError になる。"""

    def go(name, side="internal", target=None):
        target = target or page
        target.goto(f"{URLS[side]}/catalog" + (f"/{name}" if name else ""))
        expect(target.locator("html")).to_have_attribute("data-side", side)
        expect(target.locator("h1")).to_have_count(1)
        return target

    return go


@pytest.fixture(scope="session")
def urls():
    return URLS
