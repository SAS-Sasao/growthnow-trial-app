"""本人の入力の画面（SC-31・SC-32）の誤りは、欄の下に出し、送ったときはエラーの窓にも出す（画面一覧の「メッセージの出し方」）。"""
from __future__ import annotations

import uuid

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import PC, URLS, base, button, field, route, window

COMMON = base.screen_message
NEW = "umi-sora-2029-kaze"          # 架空の、決まりに合うパスワード


def closes_to(page, name):
    button(window(page, "エラー"), "閉じる").click()
    expect(window(page, "エラー")).to_have_count(0)
    expect(field(page, name)).to_be_focused()


@pytest.fixture
def change_screen(make_user, sign_in):
    user = make_user(["IT_ADMIN"], name="架空 変更")
    return sign_in(None, "SC-32", user=user), user


@pytest.mark.e2e
def test_SC32_何も入れずに変更するとエラーの窓に直す欄を並べる(change_screen):
    page, _ = change_screen
    button(page, "パスワードを変更").click()
    for name in ("今のパスワード", "新しいパスワード（確認用）"):
        expect(window(page, "エラー")).to_contain_text(name)
    closes_to(page, "今のパスワード")


@pytest.mark.e2e
def test_SC32_今のパスワードが違うとエラーの窓と欄の下に出す(change_screen):
    page, _ = change_screen
    field(page, "今のパスワード").fill("chigau-" + uuid.uuid4().hex[:8])
    field(page, "新しいパスワード").fill(NEW)
    field(page, "新しいパスワード（確認用）").fill(NEW)
    button(page, "パスワードを変更").click()
    expect(window(page, "エラー")).to_contain_text(COMMON("SC-32", "MSG-02"))
    closes_to(page, "今のパスワード")
    expect(page.get_by_text(COMMON("SC-32", "MSG-02"))).to_be_visible()


@pytest.mark.e2e
def test_SC31_何も入れずに申し込むとエラーの窓を出す(new_page):
    page = new_page(**PC)
    page.goto(URLS["internal"] + route("SC-31"))
    button(page, "再設定を申し込む").click()
    expect(window(page, "エラー")).to_contain_text("ログイン ID")
    closes_to(page, "ログイン ID")
