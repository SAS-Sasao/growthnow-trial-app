"""画面を通す試験を回す環境が、利用者の PC と同じ前提（日本の言語・時刻の地域・画面の書体）かを確かめる。

前提が外れると、ほかの試験が離れた所で落ちて原因が読めないので、ここで名指しで落とす。アプリは要らない。
"""
from __future__ import annotations

import datetime as dt

import pytest


@pytest.mark.e2e
def test_日付の欄は年から打つ日本の並びである(page):
    page.set_content("<input type='date'>")
    box = page.locator("input")
    box.focus()
    page.keyboard.type("2027")      # 年だけ。月から並ぶ言語では 0007-02-02 という日付になる
    got = box.evaluate("e => [e.validity.badInput, e.value]")
    assert got == [True, ""], f"ブラウザの言語が日本語でない（LANGUAGE=ja_JP で回す）: {got}"


@pytest.mark.e2e
def test_試験の側の時刻の地域が日本である():
    offset = dt.datetime.now().astimezone().utcoffset()
    assert offset == dt.timedelta(hours=9), f"時刻の地域が日本でない（TZ=Asia/Tokyo で回す）: {offset}"


@pytest.mark.e2e
@pytest.mark.parametrize("family", ["BIZ UDPGothic", "BIZ UDGothic"])
def test_画面の書体が入っている(page, family):
    # 字の幅の比べ方は、総称（monospace・serif）の当て方で空振りするので、実際に使った書体の名前をブラウザに聞く
    page.set_content(f"<span style=\"font-family:'{family}'\">iW1234 架空の病院</span>")
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument")["root"]["nodeId"]
    node = cdp.send("DOM.querySelector", {"nodeId": root, "selector": "span"})["nodeId"]
    used = [f["familyName"] for f in cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]]
    assert used == [family], f"書体 {family} が無く、別の書体で描いている: {used}"
