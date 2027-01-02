"""ほかの人の直しと重なった欄を、ほかの人の値に合わせて欄を離れた後は、直し直しても「他の人が先に更新しました」を出さない。

打つ途中で、たまたまほかの人の値と同じになっただけのとき（欄を離れていない）は、今までどおり知らせる（DC-253）。
"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import button, press, window, windows
from test_draft_overlap import start

CASES = [("営業事務", "医療機関マスタ登録", "00-0000-8888"), ("情報システム部", "利用者・権限管理", "架空 直し直し")]


def overlapped(sign_in, who, screen):
    """直しかけている間にほかの人が同じ欄を直し、ほかの操作の後の読み直しで重なったところ。"""
    draft = start(sign_in, who, screen)
    draft.sheet.fixed_by_other()
    draft.sheet.operate(draft.page)
    expect(window(draft.page, "完了")).to_be_visible()
    button(windows(draft.page), "閉じる").click()
    if screen == "医療機関マスタ登録":
        draft.page.get_by_role("tab", name="基本").click()
    return draft, draft.sheet.case.box(draft.page, draft.sheet.name)


@pytest.mark.e2e
@pytest.mark.parametrize("who,screen,again", CASES)
def test_ほかの人の値に合わせてから直すと_1_回で保存できる(sign_in, who, screen, again):
    draft, box = overlapped(sign_in, who, screen)
    box.fill(draft.sheet.latest)
    press(draft.page, "Tab")
    box.fill(again)
    press(draft.page, "F9")
    expect(windows(draft.page)).to_have_count(1)
    expect(window(draft.page, "完了")).to_be_visible()


@pytest.mark.e2e
@pytest.mark.parametrize("who,screen,again", CASES)
def test_打つ途中で同じ値になっただけなら_知らせる(sign_in, who, screen, again):
    draft, box = overlapped(sign_in, who, screen)
    box.fill(draft.sheet.latest)
    press(draft.page, "End")
    draft.page.keyboard.type("9")
    press(draft.page, "F9")
    expect(window(draft.page, "エラー")).to_contain_text("他の人が先に更新しました")
    assert draft.sheet.stored() == draft.sheet.overlap
