"""本人の入力の箱の欄を選んだままの Ctrl+Enter。主な操作のある画面では 1 回だけ送り、ログインの前の画面では受けない（PA-01）。"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import CLERK, CONTACT, LOGINS, PC, URLS, field, route, window, windows

TYPED = "umi-sora-2029-kaze"          # 架空の値
NAMES = ("今のパスワード", "新しいパスワード", "新しいパスワード（確認用）")


def count_posts(page, path, status=200, body="{}"):
    """path へ送った回数を数える。サーバーへは届けず、応答も決めた物を返す（見本の利用者の値を変えない）。"""
    sent = []

    def answer(call):
        if call.request.method == "GET":
            return call.fallback()
        sent.append(call.request.post_data_json)
        return call.fulfill(status=status, content_type="application/json", body=body)

    page.route(f"**{path}", answer)
    return sent


@pytest.mark.e2e
@scenario("sales/screen_operation.feature", "パスワード変更では、欄を選んだまま Ctrl+Enter を押しても、変更を 1 回だけ送る")
def test_欄を選んだままでも1回だけ送る():
    pass


@given(parsers.re("(?P<who>営業事務|医療機関担当者)が(?P<side>社内|医療機関)向けのパスワード変更で 3 つの欄を全部入れ、最後の欄を選んでいる"))
def _typed(sign_in, work, who, side):
    page = sign_in(CONTACT if who == "医療機関担当者" else CLERK, "SC-32", side="portal" if side == "医療機関" else "internal")
    work.sent = count_posts(page, "/api/auth/password")
    for name in NAMES:
        field(page, name).fill(TYPED)
    expect(field(page, NAMES[-1])).to_be_focused()


@when("その人が欄を選んだまま Ctrl+Enter を押す")
def _press(work):
    work.page.keyboard.press("Control+Enter")


@then("パスワードの変更が 1 回だけ送られ、完了の窓が出る")
def _once(work):
    expect(window(work.page, "完了")).to_be_visible()
    work.page.wait_for_timeout(300)
    assert [s["new_password"] for s in work.sent] == [TYPED]


@pytest.mark.e2e
@pytest.mark.parametrize("name", NAMES[:2])
def test_SC32_途中の欄で押しても送る(sign_in, name):
    page = sign_in(CLERK, "SC-32")
    sent = count_posts(page, "/api/auth/password")
    for each in NAMES:
        field(page, each).fill(TYPED)
    field(page, name).press("Control+Enter")
    expect(window(page, "完了")).to_be_visible()
    assert len(sent) == 1


@pytest.mark.e2e
@pytest.mark.parametrize("screen,path", [("SC-11", "/api/auth/local/login"), ("SC-31", "/api/auth/password-reset")])
def test_ログインの前の画面では受けない(new_page, screen, path):
    page = new_page(**PC)
    page.goto(URLS["internal"] + route(screen))
    sent = count_posts(page, path)
    field(page, "ログイン ID").fill("kakuu@example.invalid")
    if screen == "SC-11":
        field(page, "パスワード").fill(TYPED)
    page.keyboard.press("Control+Enter")
    page.wait_for_timeout(300)
    assert sent == []
    expect(windows(page)).to_have_count(0)


@pytest.mark.e2e
def test_SC36_欄を選んだままでも1回だけ送る(sign_in):
    page = sign_in(LOGINS["経理"], "SC-36")
    sent = count_posts(page, "/api/internal/invoice-issuer*")
    address = field(page, "住所")
    address.fill("架空県架空市架空町 9-9-9")
    address.press("Control+Enter")
    expect(windows(page)).to_have_count(1)
    expect(window(page, "完了")).to_contain_text(re.compile("変更しました|設定しました|登録しました"))
    page.wait_for_timeout(300)
    assert len(sent) == 1
