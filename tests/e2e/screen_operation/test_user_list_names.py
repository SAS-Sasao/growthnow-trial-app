"""利用者の一覧の氏名は、全角 10 字まで省かずに出る。表は横に送らない（SC-22。NF-47）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import rows, table
from test_tab_input_kept import enter, page_of

NAME = "架空国分寺　太郎次郎"          # 全角 10 字
CUT = "e => [...e.cells].map(c => [c.scrollWidth > c.clientWidth, c.innerText])"


def users():
    base = {"user_id": "U1", "user_type": "医療機関担当者", "display_name": NAME, "login_id": "local-contact01@example.com",
            "roles": ["SALES_ADMIN"], "user_status": "利用中", "locked": True, "last_login_at": "2026-12-31T14:59:00Z"}
    return [base, {**base, "user_id": "U2", "user_type": "社員", "login_id": "local-staff01@example.com"}]


@pytest.mark.e2e
@pytest.mark.parametrize("width,height", [(1366, 633), (1280, 633), (1278, 956)])
def test_氏名の全角10字が省かれない(sign_in, work, width, height):
    work.size = {"width": width, "height": height}
    page, _ = enter(sign_in, "情報システム部", "/users", lambda server: server.on("GET", r"/api/internal/users\?", page_of(users())))
    expect(rows(page)).to_have_count(2)
    page.evaluate("document.fonts.ready")
    assert len(NAME) == 10
    heads = table(page).locator("thead tr").evaluate(CUT)
    for cells in rows(page).evaluate_all(f"all => all.map({CUT})"):
        cut = {head[1]: cell for head, cell in zip(heads, cells)}
        # 長いログイン ID と、幾つも持てる役割のほかは省かない
        assert [name for name, (over, _) in cut.items() if over and name not in ("ログイン ID", "役割")] == [], cut
    assert [name for over, name in heads if over] == []
    frame = table(page).locator("xpath=..").evaluate("e => [e.scrollWidth, e.clientWidth]")
    assert frame[0] <= frame[1], frame
