"""本人の入力の箱（SC-31・SC-32）の中の案内と、新しいパスワードの補足。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import CLERK, PC, URLS, button, field, not_scrollable, nothing_covered, route, windows
from test_return_after_move import temporary

PHONE = {"viewport": {"width": 390, "height": 844}, "has_touch": True, "is_mobile": True}
UNUSABLE = ("12〜64 文字", "よく使われるもの", "ログイン ID を含むもの", "今と同じもの")


def note_of(page, name):
    return field(page, name).evaluate(
        "e => (e.getAttribute('aria-describedby') || '').split(/\\s+/).map(i => document.getElementById(i)?.innerText || '').join(' ')")


def under_heading(page, text):
    """案内が箱の中の、見出しと最初の欄の間にある。画面には 1 つだけ出る。"""
    form, notice = page.locator("main form"), page.get_by_role("main").get_by_text(text)
    expect(notice).to_have_count(1)
    expect(form.get_by_text(text)).to_be_visible()
    head, at, first = (e.bounding_box() for e in (form.get_by_role("heading"), notice, form.locator("input").first))
    assert head["y"] + head["height"] <= at["y"] and at["y"] + at["height"] <= first["y"], (head, at, first)


@pytest.mark.e2e
def test_SC32_新しいパスワードの補足に使えない物を書く(sign_in):
    text = note_of(sign_in(CLERK, "SC-32"), "新しいパスワード")
    assert all(word in text for word in UNUSABLE), text


@pytest.mark.e2e
def test_SC31_新しいパスワードの補足に使えない物を書く(new_page):
    page = new_page(**PC)
    page.goto(URLS["internal"] + route("SC-31") + "?token=kakuu")
    expect(field(page, "新しいパスワード")).to_be_visible()
    text = note_of(page, "新しいパスワード")
    assert all(word in text for word in UNUSABLE), text


@pytest.mark.e2e
@pytest.mark.parametrize("options", [PC, PHONE], ids=["PC", "携帯"])
def test_SC32_仮のパスワードの案内は箱の中に残す(sign_in, options):
    page = sign_in(CLERK, "SC-14", **options)
    temporary(page)
    page.goto(URLS["internal"] + route("SC-32"))
    button(windows(page), "閉じる").click()
    under_heading(page, "仮のパスワードを使っています")
    if options is PC:
        not_scrollable(page)
        nothing_covered(page)


@pytest.mark.e2e
@pytest.mark.parametrize("options", [PC, PHONE], ids=["PC", "携帯"])
def test_SC31_申込を受け付けた案内は箱の中に出す(new_page, options):
    page = new_page(**options)
    page.route("**/api/auth/password-reset", lambda call: call.fulfill(status=202, content_type="application/json", body="{}"))
    page.goto(URLS["internal"] + route("SC-31"))
    field(page, "ログイン ID").fill("kakuu@example.invalid")
    button(page, "再設定を申し込む").click()
    under_heading(page, "登録のあるログイン ID には、再設定の案内をメールで送りました")
    if options is PC:
        not_scrollable(page)
        nothing_covered(page)
