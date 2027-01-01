"""はい・いいえを入れるチェックの横の言葉と、補足の場所（PA-15）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import CLERK, LOGINS, field


@pytest.mark.e2e
def test_SC07_管理要否の3つのチェックに要と添える(sign_in):
    page = sign_in(LOGINS["本社の商品部"], "SC-07")
    for name in ("ロット番号管理要否", "シリアル番号管理要否", "使用期限管理要否"):
        label = page.locator("label").filter(has_text=name)
        expect(label.get_by_role("checkbox", name=name, exact=True)).to_be_visible()
        expect(label.get_by_text("要", exact=True)).to_be_visible()


@pytest.mark.e2e
@pytest.mark.parametrize("width,height", [(1366, 633), (1278, 956)])
def test_SC06_預託在庫有無の補足は名前より上に出ない(sign_in, width, height):
    page = sign_in(CLERK, "SC-06", viewport={"width": width, "height": height})
    hint = page.get_by_text("病院だけ有にできます。")
    expect(hint).to_be_visible()
    name = page.locator("label span").filter(has_text="預託在庫有無")
    at, named, box = hint.bounding_box(), name.bounding_box(), page.get_by_role("checkbox", name="預託在庫有無").bounding_box()
    beside = page.locator("label").filter(has_text="取引状態").bounding_box()
    assert abs(named["y"] - beside["y"]) <= 2, ("名前の高さが隣の欄とそろわない", named, beside)
    assert at["y"] >= named["y"] - 1 and (at["x"] >= box["x"] + box["width"] or at["y"] >= box["y"] + box["height"]), (at, named, box)
    assert field(page, "取引状態").bounding_box()["y"] <= box["y"] + 2
