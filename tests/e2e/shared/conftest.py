"""共通部品の見本（/catalog）を通す確かめの共有の fixture。

宛先は WEB_INTERNAL_URL・WEB_PORTAL_URL。つながらないときは飛ばさず落ちる。
ブラウザは module で 1 つ、画面（context と page）はテストごと。
"""
import os
import pathlib

import pytest
import yaml
from playwright.sync_api import expect, sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[3]
URLS = {
    "internal": os.environ.get("WEB_INTERNAL_URL", "http://127.0.0.1:15173").rstrip("/"),
    "portal": os.environ.get("WEB_PORTAL_URL", "http://127.0.0.1:15174").rstrip("/"),
}
expect.set_options(timeout=5000)


@pytest.fixture(scope="session")
def ui():
    return yaml.safe_load((ROOT / "docs/02-design/02-screens/ui-parts.yaml").read_text(encoding="utf-8"))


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
