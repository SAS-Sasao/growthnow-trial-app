"""メッセージの窓を閉じた後の行き先と、窓のキーの説明の言葉が合っている（PA-23）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, scenario, then, when

from e2e_screen_operation_kit import CLERK, URLS, button, field, route, window, windows

TYPED = "umi-sora-2029-kaze"          # 架空の値
NAMES = ("今のパスワード", "新しいパスワード", "新しいパスワード（確認用）")


def answer_change(page, status, body):
    page.route("**/api/auth/password", lambda call: call.fulfill(status=status, content_type="application/json", body=body))


def fill_all(page):
    for name in NAMES:
        field(page, name).fill(TYPED)


def temporary(page):
    """仮のパスワードの間の利用者として応答する。"""
    def me(call):
        answer = call.fetch()
        call.fulfill(response=answer, json={**answer.json(), "password_change_required": True})

    page.route("**/api/internal/me", me)


@pytest.mark.e2e
@scenario("sales/screen_operation.feature", "画面を移った後に窓を閉じると、移った先の最初のボタンが選ばれる")
def test_移った先の最初のボタンが選ばれる():
    pass


@given("営業事務がパスワードを変更し、メニューの画面に完了の窓が出ている")
def _changed(sign_in, work):
    page = sign_in(CLERK, "SC-32")
    answer_change(page, 200, "{}")
    fill_all(page)
    page.keyboard.press("F9")
    expect(window(page, "完了")).to_be_visible()
    expect(page).to_have_url(URLS["internal"] + route("SC-14"))
    page.wait_for_load_state("networkidle")


@when("その人が窓を Enter で閉じる")
def _close(work):
    work.page.keyboard.press("Enter")
    expect(windows(work.page)).to_have_count(0)


@then("メニューの最初のボタンが選ばれている")
def _first(work):
    first = work.page.get_by_role("main").locator("button:not([aria-disabled=true]), a[href]").first
    expect(first).to_be_focused()


@pytest.mark.e2e
def test_画面を移った後の窓には行き先を書かない(sign_in, work):
    _changed(sign_in, work)
    expect(window(work.page, "完了")).to_contain_text("Enter か Esc で閉じます。")


@pytest.mark.e2e
def test_仮のパスワードの窓は今のパスワードへ移ると書く(sign_in):
    page = sign_in(CLERK, "SC-14")
    temporary(page)
    page.goto(URLS["internal"] + route("SC-32"))
    expect(window(page, "注意")).to_contain_text("Enter か Esc で閉じ、今のパスワードへ戻ります。")
    page.keyboard.press("Enter")
    expect(field(page, "今のパスワード")).to_be_focused()


@pytest.mark.e2e
def test_ボタンへ戻る窓は元の所へ戻ると書く(sign_in):
    page = sign_in(CLERK, "SC-32")
    answer_change(page, 500, '{"code": "INTERNAL_ERROR"}')
    fill_all(page)
    press = button(page, "パスワードを変更")
    press.click()
    expect(window(page, "エラー")).to_contain_text("Enter か Esc で閉じ、元の所へ戻ります。")
    page.keyboard.press("Enter")
    expect(press).to_be_focused()
