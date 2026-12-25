"""9 画面の見かけの撮影（out/shots/access/）。ライト・ダーク・幅 390px。横のはみ出しと、表の見出しの列の固定。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_access_kit import ROOT, button, field, open_screen, sample_user, ui_login

SHOTS = ROOT / "out/shots/access"
# 画面: (画面の名前, 側, ログインする見本の利用者)
SCREENS = {
    "SC-11": ("ログイン", "internal", None),
    "SC-14": ("メニュー（社内）", "internal", "local-staff02@example.com"),
    "SC-15": ("メニュー（医療機関向け）", "portal", "local-contact01@example.com"),
    "SC-22": ("利用者・権限管理", "internal", "local-staff01@example.com"),
    "SC-23": ("操作記録照会", "internal", "local-staff01@example.com"),
    "SC-31": ("パスワード再設定", "portal", None),
    "SC-32": ("パスワード変更", "internal", "local-staff02@example.com"),
    "SC-33": ("エラー案内", "internal", "local-staff02@example.com"),
    "SC-34": ("ヘルプ・問合せ窓口", "internal", "local-staff02@example.com"),
}
LOOKS = {
    "light": {"color_scheme": "light"},
    "dark": {"color_scheme": "dark"},
    "390": {"viewport": {"width": 390, "height": 844}},
}
TABLE_SCREENS = ("SC-22", "SC-23")

# 表を横に一番右まで送っても、固定する列（見出しで探す）のセルが隠れないことを見る
PINNED = {"SC-22": "氏名", "SC-23": "操作日時"}
PINNED_STAYS = """(table, header) => {
  const heads = [...table.querySelectorAll('thead th')].map(th => th.innerText.trim());
  const index = heads.findIndex(text => text.startsWith(header));
  if (index < 0) return {heads};
  const cell = table.querySelector('tbody tr').children[index];
  let box = table.parentElement;
  while (box && box.scrollWidth <= box.clientWidth) box = box.parentElement;
  const scrolls = !!box && box !== document.documentElement;
  if (scrolls) box.scrollLeft = box.scrollWidth;
  cell.scrollIntoView({block: 'nearest', inline: 'nearest'});
  const r = cell.getBoundingClientRect();
  const outer = (scrolls ? box : document.documentElement).getBoundingClientRect();
  const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return {position: getComputedStyle(cell).position, scrolls, scrolled: scrolls ? box.scrollLeft : 0,
          inside: r.left >= outer.left - 1 && r.right <= outer.right + 1, onTop: cell.contains(hit)};
}"""


@pytest.mark.parametrize("look", list(LOOKS))
@pytest.mark.parametrize("screen", list(SCREENS))
def test_画面の見かけ(screen, look, new_page):
    title, side, login_id = SCREENS[screen]
    page = new_page(**LOOKS[look])
    if login_id:
        ui_login(page, sample_user(login_id), side)
    open_screen(page, screen, side)
    if screen == "SC-33":
        page.goto(page.url + "?reason=FORBIDDEN")
    expect(page.locator("h1")).to_have_text(title)
    if screen in TABLE_SCREENS:
        if screen == "SC-23":
            # 全部だと 1,000 件を超えて一覧が出ないことがあるので、結果「拒否」に絞って撮る
            field(page.get_by_role("search").first, "結果").select_option(label="拒否")
            button(page, "探す").click()
        expect(page.get_by_role("table").first.locator("tbody tr").first).to_be_visible()
    page.wait_for_load_state("networkidle")
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS / f"{screen}_{look}.png"), full_page=False)
    over = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert over <= 0, f"{screen} {look}: 横に {over}px はみ出している"
    if look == "390" and screen in TABLE_SCREENS:
        found = page.get_by_role("table").first.evaluate(PINNED_STAYS, PINNED[screen])
        page.screenshot(path=str(SHOTS / f"{screen}_{look}_scrolled.png"), full_page=False)
        assert found.get("position") == "sticky" and found["inside"] and found["onTop"], found
