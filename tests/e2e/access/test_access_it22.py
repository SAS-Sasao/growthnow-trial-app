"""結合テスト IT-22（ログインの失敗のロックと解除）のうち、この周の API と画面で確かめられる分。"""
from __future__ import annotations

import datetime as dt
import re
import uuid

from playwright.sync_api import expect

from e2e_access_kit import (MESSAGES, NEW_PASSWORD, URLS, button, close_window, confirm_dialog, field, fill_login,
                            log_count, open_screen, q, reset_link, route, sample_clerk, screen_message, sees, select_user,
                            session_count, ui_login, user_row)
from evidence import Evidence

WRONG = "999999"
JST = dt.timezone(dt.timedelta(hours=9))


def try_api(new_api, user, password):
    """API-113。(状態コード, code)。"""
    response = new_api(user.side).call("POST", "/api/auth/local/login",
                                       {"login_id": user.login_id, "password": password})
    return response.status, None if response.status == 200 else response.json().get("code")


def lock(new_api, user):
    for _ in range(5):
        try_api(new_api, user, WRONG)
    assert try_api(new_api, user, user.password) == (423, "ACCOUNT_LOCKED")


def login_on_screen(page, user, password):
    fill_login(page, user.login_id, password, user.side)
    page.wait_for_load_state("networkidle")


def contact(make_user):
    return make_user(["HOSPITAL_ORDER"], name="架空 担当A1")


def test_IT_22_P01(page, make_user):
    ev = Evidence("IT-22", "P1")
    user = contact(make_user)
    results = []
    for number in (1, 2):
        for _ in range(4):
            login_on_screen(page, user, WRONG)
            expect(page.get_by_text(screen_message("SC-11", "MSG-01"))).to_be_visible()
        login_on_screen(page, user, user.password)
        expect(page).to_have_url(re.compile(r"/menu$"))
        results.append(page.locator("h1").inner_text())
        ev.step(page, number)
        if number == 1:
            button(page, "ログアウト").click()
            expect(page).to_have_url(re.compile(r"/login"))
    ev.expect(page, 1, len(results) == 2, f"2 回ともメニューが開いた: {results}")


def test_IT_22_P02(new_page, new_api, make_user):
    ev = Evidence("IT-22", "P2")
    admin = make_user(["IT_ADMIN"])
    user = contact(make_user)
    mine = new_page()
    for _ in range(5):
        login_on_screen(mine, user, WRONG)
    locked_at = dt.datetime.now(JST)
    login_on_screen(mine, user, user.password)
    ok, actual = sees(mine, screen_message("SC-11", "MSG-04"))
    ev.step(mine, 1)
    status = try_api(new_api, user, user.password)
    sessions = session_count(user.user_id)
    ev.expect(mine, 1, ok and status == (423, "ACCOUNT_LOCKED") and sessions == 0,
              f"{actual}・API {status}・セッション {sessions} 行")
    it = ui_login(new_page(), admin)
    open_screen(it, "SC-22")
    select_user(it, user.login_id)
    row = it.get_by_role("row").filter(has_text=user.login_id)
    # 解ける時刻は 5 回目の失敗の 15 分後（実の時計なので前後 1 分を許す）
    times = [(locked_at + dt.timedelta(minutes=15 + d)).strftime("%H:%M") for d in (-1, 0, 1)]
    detail = it.locator("main").inner_text()
    ok = "ロック中" in row.inner_text() and any(t in detail for t in times)
    ev.expect(it, 2, ok, f"行: {row.inner_text()}・解ける時刻の見込み {times[1]}")


def test_IT_22_P04(new_page, new_api, make_user):
    ev = Evidence("IT-22", "P4")
    admin = make_user(["IT_ADMIN"])
    user = contact(make_user)
    lock(new_api, user)
    it = ui_login(new_page(), admin)
    open_screen(it, "SC-22")
    version = user_row(user.user_id).version
    where = f"user_id = {q(admin.user_id)} AND operation_type = '変更'"   # この回だけの情シスの操作
    logged = log_count(where)
    select_user(it, user.login_id)
    button(it, "ロックを解除").click()
    confirm_dialog(it)
    ok, actual = sees(it, screen_message("SC-22", "MSG-17"))
    ev.step(it, 1)
    after = user_row(user.user_id).version
    ev.expect(it, 1, ok and after == version + 1, f"{actual}・版 {version} → {after}")
    mine = ui_login(new_page(), user)
    ev.step(mine, 2)
    added = log_count(where) - logged
    ev.expect(mine, 2, added == 1, f"ログインできた・解除の操作記録 +{added} 行")


def admin_api(new_api, make_user):
    return new_api("internal", make_user(["IT_ADMIN"]))


def unlock(api, user_id, version):
    return api.call("POST", f"/api/internal/users/{user_id}/unlock", {"version": version})


def test_IT_22_P05(page, new_api, make_user):
    ev = Evidence("IT-22", "P5")
    user = contact(make_user)
    api = admin_api(new_api, make_user)
    version = user_row(user.user_id).version
    open_screen(page, "SC-11", "portal")
    response = unlock(api, user.user_id, version)
    ev.step(page, 1)
    body = response.json()
    after = user_row(user.user_id).version
    ev.expect(page, 1, response.status == 200 and body.get("locked") is False and after == version + 1,
              f"API {response.status} {body}・版 {after}")
    ui_login(page, user)
    ev.expect(page, 2, True, "ログインできた: " + page.locator("h1").inner_text())


def test_IT_22_P06(page, new_api, make_user):
    ev = Evidence("IT-22", "P6")
    user = contact(make_user)
    lock(new_api, user)
    ui_login(page, sample_clerk(), "internal")
    response = unlock(new_api("internal", sample_clerk()), user.user_id, user_row(user.user_id).version)
    ev.step(page, 1)
    status = try_api(new_api, user, user.password)
    ev.expect(page, 1, response.status == 403 and "FORBIDDEN" in response.text()
              and status == (423, "ACCOUNT_LOCKED"),
              f"API {response.status} {response.text()[:100]}・本人のログイン {status}")


def test_IT_22_P07(page, new_api, make_user):
    ev = Evidence("IT-22", "P7")
    admin = make_user(["IT_ADMIN"])
    ui_login(page, admin)
    response = unlock(new_api("internal", admin), str(uuid.uuid4()), 1)
    ev.step(page, 1)
    body = response.json()
    ok = response.status == 404 and body.get("code") == "NOT_FOUND" and "見つかりません" in body.get("detail", "")
    ev.expect(page, 1, ok, f"API {response.status} {body}")


def test_IT_22_P08(page, new_api, make_user):
    ev = Evidence("IT-22", "P8")
    admin = make_user(["IT_ADMIN"])
    user = contact(make_user)
    lock(new_api, user)
    ui_login(page, admin)
    api = new_api("internal", admin)
    version = user_row(user.user_id).version
    where = f"user_id = {q(admin.user_id)} AND operation_type = '変更'"   # この回だけの情シスの操作
    logged = log_count(where)
    first = unlock(api, user.user_id, version)
    second = unlock(api, user.user_id, version)
    ev.step(page, 1)
    added = log_count(where) - logged
    status = try_api(new_api, user, user.password)
    ok = (first.status == 200 and second.status == 409 and "VERSION_CONFLICT" in second.text()
          and user_row(user.user_id).version == version + 1 and status == (200, None) and added == 1)
    ev.expect(page, 1, ok, f"{first.status}・{second.status}・版 {user_row(user.user_id).version}・"
                           f"本人のログイン {status}・解除の記録 +{added}")


def test_IT_22_P09(new_page, new_api, make_user):
    ev = Evidence("IT-22", "P9")
    first, second = make_user(["IT_ADMIN"]), make_user(["IT_ADMIN"])
    user = contact(make_user)
    lock(new_api, user)
    a, b = ui_login(new_page(), first), ui_login(new_page(), second)
    for p in (a, b):
        open_screen(p, "SC-22")
        select_user(p, user.login_id)
    button(a, "ロックを解除").click()
    confirm_dialog(a)
    expect(a.get_by_text(screen_message("SC-22", "MSG-17"))).to_be_visible()
    button(b, "ロックを解除").click()
    confirm_dialog(b)
    ok, actual = sees(b, MESSAGES["VERSION_CONFLICT"])
    ev.step(b, 1)
    ev.expect(b, 1, ok, actual)


def test_IT_22_P10(new_page, new_api, make_user, broken):
    ev = Evidence("IT-22", "P10")
    admin = make_user(["IT_ADMIN"])
    user = contact(make_user)
    lock(new_api, user)
    it = ui_login(new_page(), admin)
    open_screen(it, "SC-22")
    version = user_row(user.user_id).version
    select_user(it, user.login_id)
    broken("operation_log")
    button(it, "ロックを解除").click()
    confirm_dialog(it)
    ok, actual = sees(it, MESSAGES["OPERATION_LOG_FAILED"])
    ev.step(it, 1)
    ev.expect(it, 1, ok, actual)
    broken.restore()
    status = try_api(new_api, user, user.password)
    after = user_row(user.user_id).version
    ev.expect(it, 2, status == (423, "ACCOUNT_LOCKED") and after == version, f"本人のログイン {status}・版 {after}")


def test_IT_22_P12(page, new_api, make_user):
    ev = Evidence("IT-22", "P12")
    user = contact(make_user)
    lock(new_api, user)
    open_screen(page, "SC-31", "portal")
    field(page, "ログイン ID").fill(user.login_id)
    button(page, "再設定を申し込む").click()
    expect(page.get_by_text(screen_message("SC-31", "MSG-01"))).to_be_visible()
    page.goto(reset_link(user.email))
    field(page, "新しいパスワード").fill(NEW_PASSWORD)
    field(page, "新しいパスワード（確認用）").fill(NEW_PASSWORD)
    button(page, "パスワードを設定").click()
    expect(page.get_by_text(screen_message("SC-31", "MSG-02"))).to_be_visible()
    ev.step(page, 1)
    # 続く失敗が 1 回目から数えられること（4 回失敗しても入れる）
    fails = [try_api(new_api, user, WRONG) for _ in range(4)]
    user.password = NEW_PASSWORD
    ui_login(page, user)
    ev.step(page, 2)
    ev.expect(page, 1, all(f == (401, "LOGIN_FAILED") for f in fails),
              f"待たずにログインできた（直前の失敗 4 回は {sorted(set(fails))}）")


def test_IT_22_P13(page, new_api, make_user):
    ev = Evidence("IT-22", "P13")
    user = contact(make_user)
    nobody = "nanashi-" + uuid.uuid4().hex[:8]
    seen = []
    for number, login_id in enumerate((nobody, user.login_id), 1):
        with page.expect_response(lambda r: r.url.endswith("/api/auth/local/login")) as caught:
            fill_login(page, login_id, WRONG, "portal")
        ok, actual = sees(page, screen_message("SC-11", "MSG-01"))
        ev.step(page, number)
        seen.append((caught.value.status, caught.value.json().get("code"), ok, actual))
    ev.expect(page, 1, seen[0] == seen[1] and seen[0][:3] == (401, "LOGIN_FAILED", True), f"{seen}")
    rows = log_count(f"login_id_input = {q(nobody)} AND user_id IS NULL")
    ev.expect(page, 2, rows == 1, f"{nobody} の操作記録（利用者 ID 空）{rows} 件")


def change_wrong(page, new_password, again=False):
    if again:
        close_window(page)   # 前の誤りの窓（PA-23）
    field(page, "今のパスワード").fill(WRONG)
    field(page, "新しいパスワード").fill(new_password)
    field(page, "新しいパスワード（確認用）").fill(new_password)
    with page.expect_response(lambda r: r.url.endswith("/api/auth/password")) as caught:
        button(page, "パスワードを変更").click()
    return caught.value.status, caught.value.json().get("code")


def test_IT_22_P14(new_page, new_api, make_user):
    ev = Evidence("IT-22", "P14")
    user = contact(make_user)
    pc = ui_login(new_page(), user)
    ui_login(new_page(), user)
    open_screen(pc, "SC-32", "portal")
    four = [change_wrong(pc, NEW_PASSWORD, again=n > 0) for n in range(4)]
    ev.step(pc, 1)
    alive = session_count(user.user_id)
    ev.expect(pc, 1, {c for _, c in four} == {"CURRENT_PASSWORD_MISMATCH"} and alive == 2 and
              pc.url.endswith(route("SC-32")), f"4 回 {sorted(set(four))}・セッション {alive} 行")
    fifth = change_wrong(pc, NEW_PASSWORD, again=True)
    expect(pc).to_have_url(re.compile(re.escape(URLS["portal"]) + r"/login"))
    ev.step(pc, 2)
    sessions = session_count(user.user_id)
    shot = ev.hold(pc, 2)    # パスワードが変わらないことは、ロックを解除してから確かめる
    status = try_api(new_api, user, user.password)
    login_on_screen(pc, user, user.password)
    ok, actual = sees(pc, screen_message("SC-11", "MSG-04"))
    ev.step(pc, 3)
    ev.expect(pc, 3, ok and status == (423, "ACCOUNT_LOCKED"), f"{actual}・API {status}")
    released = unlock(admin_api(new_api, make_user), user.user_id, user_row(user.user_id).version)
    assert released.status == 200, released.text()
    changed, kept = try_api(new_api, user, NEW_PASSWORD), try_api(new_api, user, user.password)
    ev.expect(pc, 2, fifth == (423, "ACCOUNT_LOCKED") and sessions == 0 and kept == (200, None)
              and changed == (401, "LOGIN_FAILED"),
              f"API {fifth}・セッション {sessions} 行・解除の後のログインは前のパスワード {kept[0]}・新しい値 {changed[0]}",
              image=shot)

