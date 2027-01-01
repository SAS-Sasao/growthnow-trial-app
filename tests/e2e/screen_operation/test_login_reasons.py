"""SC-11 ログイン: 認証の基盤から理由の印（reason）を付けて戻ったとき、エラーの窓で理由を出し、閉じた後も箱の中に残す。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import PC, URLS, base, button, field, route, window


@pytest.mark.e2e
@pytest.mark.parametrize("side", ["internal", "portal"])
@pytest.mark.parametrize("reason,message_id", [("LOGIN_FAILED", "MSG-01"), ("ACCOUNT_SUSPENDED", "MSG-02"), ("ACCOUNT_LOCKED", "MSG-04")])
def test_SC11_理由の印を付けて戻るとエラーの窓で理由を出す(new_page, side, reason, message_id):
    page = new_page(**PC)
    page.goto(f"{URLS[side]}{route('SC-11')}?reason={reason}")
    text = base.screen_message("SC-11", message_id)
    expect(window(page, "エラー")).to_contain_text(text)
    button(window(page, "エラー"), "閉じる").click()
    expect(window(page, "エラー")).to_have_count(0)
    expect(field(page, "ログイン ID")).to_be_focused()
    expect(page.get_by_role("main").get_by_text(text)).to_be_visible()
