"""マスタの 7 画面のライト・ダーク・幅 390px を撮り、横へのはみ出しが無いことを確かめる。

画像は out/shots/master/。開くのは手元の見本データ（seeds/local）のコード。データは変えない。
"""
from __future__ import annotations

import pytest

from master_e2e import ROOT, browser, login, make_user, new_api, open_path, playwright, setup

SHOTS = ROOT / "out/shots/master"
SCREENS = [
    ("SC-06", "/sc-06?code=LOCAL001", "SALES_ADMIN"),
    ("SC-07", "/sc-07?code=LOCALP0001", "PRODUCT"),
    ("SC-08", "/sc-08?institution=LOCAL001&product=LOCALP0001&from=2026-04-01", "SALES_ADMIN"),
    ("SC-21", "/sc-21", "SALES_ADMIN"),
    ("SC-29", "/sc-29?code=LOCALB01", "ACCOUNTING"),
    ("SC-35", "/sc-35", "IT_ADMIN"),
    ("SC-36", "/sc-36", "ACCOUNTING"),
]
LOOKS = {"light": ("light", 1280, 800), "dark": ("dark", 1280, 800), "390": ("light", 390, 844)}


@pytest.mark.parametrize("look", list(LOOKS))
@pytest.mark.parametrize("screen, path, role", SCREENS, ids=[s[0] for s in SCREENS])
def test_screen_look(setup, browser, screen, path, role, look):
    scheme, width, height = LOOKS[look]
    who = setup.who("見かけ", role, "架空 見かけ", "S01")
    context = browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, locale="ja-JP")
    try:
        page = context.new_page()
        login(lambda: page, who)
        open_path(page, path)
        SHOTS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SHOTS / f"{screen}_{look}.png"), full_page=True)
        over = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert over <= 0, f"{screen} {look}: 横に {over}px はみ出す"
    finally:
        context.close()
