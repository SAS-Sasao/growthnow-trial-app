"""ログインの空の欄の誤りの出し方（SC-11・PA-15）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, scenario, then, when

from e2e_screen_operation_kit import PC, URLS, button, field, route, window, windows

NAMES = ("ログイン ID", "パスワード")


def login_screen(new_page, work):
    page = work.page = new_page(**PC)
    work.sent = []

    def refuse(call):
        work.sent.append(call.request.post_data_json)
        call.fulfill(status=401, content_type="application/problem+json", body='{"code": "LOGIN_FAILED"}')

    page.route("**/api/auth/local/login", refuse)
    page.goto(URLS["internal"] + route("SC-11"))
    expect(field(page, "ログイン ID")).to_be_visible()
    return page


@pytest.mark.e2e
@scenario("sales/screen_operation.feature", "ログインに失敗して空になったパスワードの欄には、必須の誤りを出さない")
def test_失敗した後に必須の誤りを出さない():
    pass


@pytest.mark.e2e
@scenario("sales/screen_operation.feature", "何も入れずにログインすると、直す欄が窓に並び、最初の欄へ移る")
def test_空で押すと窓に並ぶ():
    pass


@given("社員がログインの画面で、誤ったパスワードを入れて Enter を押し、エラーの窓が出ている")
def _refused(new_page, work):
    page = login_screen(new_page, work)
    field(page, "ログイン ID").fill("kakuu@example.invalid")
    field(page, "パスワード").fill("machigai-no-atai-1")
    page.keyboard.press("Enter")
    expect(window(page, "エラー")).to_be_visible()


@when("その人が窓を Enter で閉じる")
def _close(work):
    work.page.keyboard.press("Enter")
    expect(windows(work.page)).to_have_count(0)


@then("空のパスワードの欄が選ばれ、欄の下に誤りが出ていない")
def _quiet(work):
    password = field(work.page, "パスワード")
    expect(password).to_be_focused()
    expect(password).to_have_value("")
    expect(password).not_to_have_attribute("aria-invalid", "true")
    expect(work.page.get_by_role("form").get_by_text("パスワードを入れてください")).to_have_count(0)


@given("社員がログインの画面を開き、何も入れていない")
def _blank(new_page, work):
    login_screen(new_page, work)


@when("その人がログインを押す")
def _press(work):
    button(work.page, "ログイン").click()


@then("エラーの窓にログイン ID とパスワードが並び、何も送られていない")
def _listed(work):
    items = window(work.page, "エラー").get_by_role("listitem")
    expect(items).to_have_count(2)
    for at, name in enumerate(NAMES):
        expect(items.nth(at)).to_contain_text(name)
    assert work.sent == []


@then("窓を閉じると、ログイン ID の欄が選ばれている")
def _first(work):
    button(windows(work.page), "閉じる").click()
    expect(field(work.page, "ログイン ID")).to_be_focused()
    for name in NAMES:
        expect(field(work.page, name)).to_have_attribute("aria-invalid", "true")
