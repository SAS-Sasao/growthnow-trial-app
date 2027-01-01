"""画面の振る舞いの細部（SC-11・SC-31・SC-23）。起動中の画面に向ける。"""
from __future__ import annotations

import datetime as dt
import re
import uuid

from playwright.sync_api import expect

from e2e_access_kit import (NEW_PASSWORD, button, field, fill_login, more_field, open_screen, psql, q, reset_link,
                            sample_admin, ui_login)


def test_誤ったパスワードで押すとログインできないことだけを出す(page, make_user):
    user = make_user(["SALES"])

    fill_login(page, user.login_id, "chigau-password-00")

    expect(page.get_by_text("ログインできませんでした")).to_be_visible()
    page.wait_for_load_state("networkidle")
    expect(page.get_by_text("パスワードを入れてください")).to_have_count(0)


def test_再設定のリンクを開くとアドレスの欄からtokenが消え最後まで設定できる(page, new_page, make_user):
    user = make_user(["HOSPITAL_ORDER"])
    open_screen(page, "SC-31", "portal")
    field(page, "ログイン ID").fill(user.login_id)
    button(page, "再設定を申し込む").first.click()
    expect(page.get_by_text("再設定の案内をメールで送りました")).to_be_visible()
    link = reset_link(user.email)

    opened = new_page()
    opened.goto(link)
    expect(field(opened, "新しいパスワード")).to_be_visible()
    expect(opened).not_to_have_url(re.compile("token="))

    field(opened, "新しいパスワード").fill(NEW_PASSWORD)
    field(opened, "新しいパスワード（確認用）").fill(NEW_PASSWORD)
    button(opened, "パスワードを設定").first.click()
    expect(opened.get_by_text("新しいパスワードを設定しました")).to_be_visible()
    user.password = NEW_PASSWORD
    ui_login(new_page(), user, "portal")


def test_操作記録の終わりの日はその日の最後の行を含み翌日0時の行を含まない(page):
    mark = f"e2e-{uuid.uuid4().hex[:10]}"
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    last_day = today - dt.timedelta(days=30)
    rows = ((f"{last_day}T12:00:00+09:00", "終わりの日の昼の行"),
            (f"{last_day}T23:59:59.9+09:00", "終わりの日の最後の行"),
            (f"{last_day + dt.timedelta(days=1)}T00:00:00+09:00", "翌日0時の行"))
    for at, detail in rows:
        psql("INSERT INTO operation_log (operated_at, operation_type, function_id, result, target_key, "
             "operation_detail, created_by, created_program, updated_by, updated_program) VALUES "
             f"({q(at)}, '参照', 'FN-043', '成功', {q(mark)}, {q(detail)}, 'BATCH', 'TEST', 'BATCH', 'TEST')")

    ui_login(page, sample_admin(), "internal")
    open_screen(page, "SC-23")
    search = page.get_by_role("search").first
    search.get_by_label("操作日時 から").fill(f"{last_day}T00:00")
    search.get_by_label("操作日時 まで").fill(f"{last_day}T23:59")
    more_field(search, "対象キー").fill(mark)
    with page.expect_response(lambda r: "operation-logs" in r.url and mark in r.url) as found:
        button(search, "探す").click()
    assert found.value.status == 200, found.value.text()
    page.wait_for_load_state("networkidle")

    table = page.get_by_role("table").first
    expect(table.get_by_text("終わりの日の昼の行")).to_be_visible()  # 条件と表示が効いていることの対照
    expect(table.get_by_text("終わりの日の最後の行")).to_be_visible()
    expect(table.get_by_text("翌日0時の行")).to_have_count(0)
