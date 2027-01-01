"""利用者・権限管理の窓の「何についてか」は、氏名とログイン ID で出す。内部の識別子（利用者 ID）は出さない（PA-23 の対象）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import button, entry, field, rows, window, windows
from test_tab_input_kept import enter, page_of
from test_working_fields import USER

USER_ID = "b84bafa5-70f8-4263-a745-8641d5c12b68"          # 架空の値（本物と同じ 36 桁の形）
ACTIVE = {**USER, "user_id": USER_ID}
WHO = "架空 社員（e9@example.invalid）"


def open_user(sign_in, data):
    shown = {**data, "display_name": "架空 社員", "roles": ["SALES_ADMIN"], "last_login_at": None}

    def install(server):
        server.on("GET", r"/api/internal/users\?", page_of([shown]))
        server.on("GET", rf"/api/internal/users/{USER_ID}$", (200, data))
        for method in ("POST", "PUT"):
            server.on(method, rf"/api/internal/users/{USER_ID}(/|$)", (200, {}))

    page, _ = enter(sign_in, "情報システム部", "/users", install)
    rows(page).first.click()
    expect(field(entry(page), "氏名")).to_have_value("架空 社員")
    return page


def about(page, kind, who=WHO):
    shown = window(page, kind)
    expect(shown).to_contain_text(who)
    expect(shown).not_to_contain_text(USER_ID)


@pytest.mark.e2e
@pytest.mark.parametrize("name,data", [
    ("役割を割り当てる", ACTIVE),
    ("仮のパスワードを発行", ACTIVE),
    ("ロックを解除", {**ACTIVE, "locked": True, "locked_until": "2027-01-01T01:00:00Z"}),
    ("利用者を止める", ACTIVE),
])
def test_確認と完了の窓に氏名とログインIDが出る(sign_in, name, data):
    page = open_user(sign_in, data)
    button(entry(page), name).click()
    about(page, "確認")
    windows(page).get_by_role("button").filter(has_text="はい").click()
    about(page, "完了")


@pytest.mark.e2e
def test_再開の完了の窓に氏名とログインIDが出る(sign_in):
    page = open_user(sign_in, {**ACTIVE, "user_status": "停止", "suspended_on": "2026-12-28"})
    button(entry(page), "利用者を再開").click()
    about(page, "完了")


@pytest.mark.e2e
def test_変更の窓は_確認では今の名前_完了では直した名前を出す(sign_in):
    page = open_user(sign_in, ACTIVE)
    field(entry(page), "氏名").fill("架空 改姓")
    field(entry(page), "ログイン ID").fill("new9@example.invalid")
    field(entry(page), "メールアドレス").fill("new9@example.invalid")
    button(page, "利用者を変更").click()
    about(page, "確認")
    windows(page).get_by_role("button").filter(has_text="はい").click()
    about(page, "完了", "架空 改姓（new9@example.invalid）")


@pytest.mark.e2e
def test_直しかけの氏名は_ほかの操作の窓に出さない(sign_in):
    """役割の割り当ては氏名を送らないので、保存していない氏名で「割り当てました」と言わない。"""
    page = open_user(sign_in, ACTIVE)
    field(entry(page), "氏名").fill("架空 直しかけ")
    button(entry(page), "役割を割り当てる").click()
    about(page, "確認")
    windows(page).get_by_role("button").filter(has_text="はい").click()
    about(page, "完了")
