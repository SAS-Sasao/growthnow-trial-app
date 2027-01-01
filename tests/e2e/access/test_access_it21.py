"""結合テスト IT-21（パスワード再設定・変更と仮のパスワードの発行）のうち、この周の API と画面で確かめられる分。"""
from __future__ import annotations

import re
import types
import uuid

from playwright.sync_api import expect

from e2e_access_kit import (MESSAGES, NEW_PASSWORD, PASSWORD, URLS, button, close_window, compose, confirm_dialog, field, fill_login,
                            log_count, mail_count, mailed_password, mails_to, menu_link, open_screen, psql, q, reset_link, route,
                            sample_clerk, screen_message, sees, select_user, session_count, ui_login, user_row)
from evidence import Evidence

ACCEPTED = screen_message("SC-31", "MSG-01")


def request_reset(page, login_id, side="portal"):
    open_screen(page, "SC-31", side)
    field(page, "ログイン ID").fill(login_id)
    button(page, "再設定を申し込む").click()


def set_new_password(page, password):
    field(page, "新しいパスワード").fill(password)
    field(page, "新しいパスワード（確認用）").fill(password)
    button(page, "パスワードを設定").click()


def change_password(page, current, new):
    field(page, "今のパスワード").fill(current)
    field(page, "新しいパスワード").fill(new)
    field(page, "新しいパスワード（確認用）").fill(new)
    button(page, "パスワードを変更").click()


def can_login(new_api, user, password):
    response = new_api(user.side).call("POST", "/api/auth/local/login",
                                       {"login_id": user.login_id, "password": password})
    return response.status == 200


def contact(make_user, **kwargs):
    return make_user(["HOSPITAL_ORDER"], name="架空 担当A1", **kwargs)


def test_IT_21_P01(page, new_api, make_user):
    ev = Evidence("IT-21", "P1")
    user = contact(make_user)
    where = f"(user_id = {q(user.user_id)} OR login_id_input = {q(user.login_id)}) AND operation_type <> 'ログイン'"
    mails, logged = len(mails_to(user.email)), log_count(where)
    open_screen(page, "SC-11", "portal")
    button(page, "パスワードを忘れた方").or_(page.get_by_role("link", name="パスワードを忘れた方")).click()
    # ログインの画面にも同じ名前の欄があるので、再設定の画面に替わってから入れる
    expect(page.get_by_role("heading", level=1)).to_have_text("パスワード再設定")
    field(page, "ログイン ID").fill(user.login_id)
    button(page, "再設定を申し込む").click()
    ok, actual = sees(page, ACCEPTED)
    ev.step(page, 1)
    ev.expect(page, 1, ok, actual)
    sent = len(mails_to(user.email)) - mails
    ev.expect(page, 2, sent == 1, f"再設定の案内のメール {sent} 通")
    page.goto(reset_link(user.email))
    set_new_password(page, NEW_PASSWORD)
    ok, actual = sees(page, screen_message("SC-31", "MSG-02"))
    ev.step(page, 2)
    sessions = session_count(user.user_id)
    ev.expect(page, 3, ok and sessions == 0, f"{actual}・セッション {sessions} 行")
    added = log_count(where) - logged
    leaked = log_count(f"{where} AND operation_detail LIKE '%{NEW_PASSWORD}%'")
    fill_login(page, user.login_id, NEW_PASSWORD, "portal")
    expect(page).to_have_url(re.compile(r"/menu$"))
    ev.step(page, 3)
    heading = page.locator("h1").inner_text()
    each = [log_count(f"{where} AND operation_detail = {q(detail)}")
            for detail in ("パスワード再設定の申込", "パスワードの再設定")]
    page.context.clear_cookies()
    fill_login(page, user.login_id, PASSWORD, "portal")     # 前のパスワードは画面で断られる
    refused, actual = sees(page, screen_message("SC-11", "MSG-01"))
    ev.expect(page, 4, heading == "メニュー（医療機関向け）" and refused and "/login" in page.url,
              f"新しいパスワードで「{heading}」・前のパスワードでは「{actual}」")
    ev.expect(page, 5, added == 2 and each == [1, 1] and leaked == 0,
              f"申込と設定の操作記録 +{added} 行（申込 {each[0]}・設定 {each[1]}）・値の残り {leaked} 件")


def test_IT_21_P02(page, new_api, make_user):
    ev = Evidence("IT-21", "P2")
    stopped, registered = contact(make_user), contact(make_user)
    admin = make_user(["IT_ADMIN"])
    api = new_api("internal", admin)
    response = api.call("POST", f"/api/internal/users/{stopped.user_id}/suspend",
                        {"version": user_row(stopped.user_id).version, "suspended_on": psql("SELECT current_date")})
    assert response.status == 200, response.text()
    nobody = "nanashi-" + uuid.uuid4().hex[:8]

    def apply(login_id):
        with page.expect_response(lambda r: r.url.endswith("/api/auth/password-reset")) as caught:
            request_reset(page, login_id)
        shown, actual = sees(page, ACCEPTED)
        return (caught.value.status, caught.value.json()), shown, actual

    before = mail_count()
    results = []
    for number, login_id in enumerate((nobody, stopped.login_id), 1):
        results.append(apply(login_id))
        ev.step(page, number)
    sent = mail_count() - before
    results.append(apply(registered.login_id))     # 比べる相手（登録のあるログイン ID）
    bodies = [r[0] for r in results]
    shown = [r[1] for r in results]
    ev.expect(page, 1, bodies[0] == bodies[1] == bodies[2] and bodies[0][0] == 202 and all(shown),
              f"API（無い・停止・登録あり）{bodies}・画面の案内 {shown}・{results[-1][2]}")
    ev.expect(page, 2, sent == 0, f"無い ID と停止の利用者の申込で増えたメール {sent} 通")
    detail = "operation_detail = 'パスワード再設定の申込'"
    anonymous = log_count(f"login_id_input = {q(nobody)} AND user_id IS NULL AND {detail}")
    other = log_count(f"user_id = {q(stopped.user_id)} AND {detail}")
    ev.expect(page, 3, anonymous == 1 and other == 1,
              f"{nobody} の申込の行 {anonymous} 件（利用者 ID 空）・停止の利用者の申込の行 {other} 件")


def test_IT_21_P04(page, new_api, make_user):
    ev = Evidence("IT-21", "P4")
    user = contact(make_user)
    request_reset(page, user.login_id)
    expect(page.get_by_text(ACCEPTED)).to_be_visible()
    link = reset_link(user.email)
    page.goto(link)
    set_new_password(page, NEW_PASSWORD)
    expect(page.get_by_text(screen_message("SC-31", "MSG-02"))).to_be_visible()
    page.goto(link)
    set_new_password(page, "umi-kawa-2028")
    ok, actual = sees(page, screen_message("SC-31", "MSG-03"))
    ev.step(page, 1)
    ev.expect(page, 1, ok, actual)
    kept = can_login(new_api, user, NEW_PASSWORD)
    ev.expect(page, 2, kept, f"{NEW_PASSWORD} でのログイン {'できる' if kept else 'できない'}")


POLICY = screen_message("SC-32", "MSG-03")
LONG = ("kumo-yama-24" * 5) + "abcd"   # 64 文字


def test_IT_21_P05(page, new_api, make_user):
    ev = Evidence("IT-21", "P5")
    # (新しいパスワードの作り方, 変えられるか)。ログイン ID を含むものは利用者ごとに作る
    cases = [(lambda u: "kumo-yama-2", False), (lambda u: "kumo-yama-24", True), (lambda u: LONG, True),
             (lambda u: LONG + "e", False), (lambda u: "password1234", False),
             (lambda u: u.login_id + "-yama24", False)]
    accepted, rejected = [], []
    for make_value, allowed in cases:
        # 仕様のログイン ID は「tantou-a1」の形（メールアドレスでない）
        user = contact(make_user, plain_login_id=True)
        value = make_value(user)
        page.context.clear_cookies()
        ui_login(page, user)
        open_screen(page, "SC-32", "portal")
        with page.expect_response(lambda r: r.url.endswith("/api/auth/password")) as caught:
            change_password(page, user.password, value)
        if allowed:
            accepted.append((len(value), caught.value.status == 204))
            expect(page).to_have_url(re.compile(r"/menu$"))
        else:
            code = caught.value.status if caught.value.status == 204 else caught.value.json().get("code")
            ok, _ = sees(page, POLICY)
            kept = can_login(new_api, user, user.password)
            rejected.append((len(value), code == "PASSWORD_POLICY_VIOLATION" and ok and kept))
    ev.step(page, 1)
    ev.expect(page, 1, all(ok for _, ok in accepted), f"変更できた（字数, 結果）{accepted}")
    ev.expect(page, 2, all(ok for _, ok in rejected), f"断った（字数, 結果）{rejected}")


def test_IT_21_P06(page, new_api, make_user):
    ev = Evidence("IT-21", "P6")
    user = contact(make_user)
    api = new_api("portal", user)
    assert api.call("POST", "/api/auth/password",
                    {"current_password": user.password, "new_password": NEW_PASSWORD}).status == 204
    user.password = NEW_PASSWORD
    ui_login(page, user)
    open_screen(page, "SC-32", "portal")
    change_password(page, NEW_PASSWORD, NEW_PASSWORD)
    ok, actual = sees(page, POLICY)
    ev.step(page, 1)
    ev.expect(page, 1, ok, actual)


def test_IT_21_P07(page, new_api, make_user):
    ev = Evidence("IT-21", "P7")
    user = contact(make_user)
    ui_login(page, user)
    open_screen(page, "SC-32", "portal")
    change_password(page, "999999", NEW_PASSWORD)
    ok, actual = sees(page, screen_message("SC-32", "MSG-02"))
    ev.step(page, 1)
    kept = can_login(new_api, user, user.password)
    ev.expect(page, 1, ok and kept, f"{actual}・前のパスワードでのログイン {'できる' if kept else 'できない'}")


def test_IT_21_P08(new_page, make_user):
    ev = Evidence("IT-21", "P8")
    user = contact(make_user)
    pc = ui_login(new_page(), user)
    tablet = ui_login(new_page(viewport={"width": 1280, "height": 800}), user)
    open_screen(pc, "SC-32", "portal")
    change_password(pc, user.password, NEW_PASSWORD)
    ok, actual = sees(pc, screen_message("SC-32", "MSG-01"))
    ev.step(pc, 1)
    # 変更の後の行き先へ移る前に撮る。セッションは PC の 1 行
    sessions = session_count(user.user_id)
    ev.expect(pc, 1, ok and sessions == 1, f"{actual}・セッション {sessions} 行")
    open_screen(tablet, "SC-15", "portal")
    ok, actual = sees(tablet, MESSAGES["UNAUTHENTICATED"])
    ev.step(tablet, 2)
    ev.expect(tablet, 2, ok and "/login" in tablet.url, f"{actual}・{tablet.url}")


def issue_on_screen(it, login_id):
    select_user(it, login_id)
    button(it, "仮のパスワードを発行").click()
    confirm_dialog(it)


def test_IT_21_P09(new_page, new_api, make_user):
    ev = Evidence("IT-21", "P9")
    admin = make_user(["IT_ADMIN"])
    user = contact(make_user)
    mine = ui_login(new_page(), user)
    it = ui_login(new_page(), admin)
    open_screen(it, "SC-22")
    before = user_row(user.user_id).version
    with it.expect_response(lambda r: r.url.endswith("/temporary-password")) as issued:
        issue_on_screen(it, user.login_id)
    ok, actual = sees(it, screen_message("SC-22", "MSG-16"))
    ev.step(it, 1)
    version, sessions = user_row(user.user_id).version, session_count(user.user_id)
    temporary = mailed_password(user.email)
    body = issued.value.text()
    hidden = temporary not in body
    ev.expect(it, 1, ok and version == before + 1 and sessions == 0 and hidden,
              f"{actual}・版 {before} → {version}・セッション {sessions} 行・応答 "
              f"{body[:160] if hidden else '（パスワードを含む）'}")
    fill_login(mine, user.login_id, temporary, "portal")
    expect(mine).to_have_url(re.compile(r"/password$"))
    notice, actual = sees(mine, MESSAGES["PASSWORD_CHANGE_REQUIRED"])
    ev.step(mine, 2)
    ev.expect(mine, 2, notice, actual)
    close_window(mine)
    user.password = temporary
    api = new_api("portal", user)
    response = api.call("POST", "/api/portal/orders", {"lines": []})
    others = [api.call("GET", path).status for path in ("/api/portal/me", "/api/help")]
    # 変更の API が使えることは、今のパスワードの誤りが返る（403 でない）ことで見る。ログアウトは別のセッションで見る
    change = api.call("POST", "/api/auth/password", {"current_password": "999999", "new_password": NEW_PASSWORD})
    out = new_api("portal", user).call("POST", "/api/portal/auth/logout", {"reason": "操作"})
    orders = int(psql("SELECT count(*) FROM order_header"))
    ev.expect(mine, 3, response.status == 403 and "PASSWORD_CHANGE_REQUIRED" in response.text()
              and others == [200, 200] and "CURRENT_PASSWORD_MISMATCH" in change.text() and out.status == 204
              and orders == 0,
              f"API-010 {response.status} {response.text()[:100]}・自分の情報とヘルプ {others}・変更の API "
              f"{change.status} {change.json().get('code')}・ログアウト {out.status}・受注 {orders} 件")
    flags = psql(f"SELECT password_change_required FROM session WHERE user_id = {q(user.user_id)}").split()
    ev.expect(mine, 4, bool(flags) and set(flags) == {"t"}, f"セッションの仮のパスワードの印 {flags}")
    change_password(mine, temporary, NEW_PASSWORD)
    expect(mine).to_have_url(re.compile(r"/menu$"))
    ev.step(mine, 3)
    # Web 注文の画面はまだ作っていないので、メニューでは「準備中」で押せない（DC-202）。道筋を直に開き、
    # パスワードの変更やログインへ戻されないことを見る
    expect(menu_link(mine, "Web 注文")).to_be_visible()
    open_screen(mine, "SC-02", "portal")
    mine.wait_for_load_state("networkidle")
    ev.step(mine, 4)
    # 期待 5（Web 注文の画面が使える）は Web 注文（SC-02）が後の feature なので行を書かない
    assert "/password" not in mine.url and "/login" not in mine.url, mine.url


def test_IT_21_P10(page, new_api, make_user):
    ev = Evidence("IT-21", "P10")
    user = contact(make_user)
    ui_login(page, sample_clerk(), "internal")
    version, mails = user_row(user.user_id).version, len(mails_to(user.email))
    response = new_api("internal", sample_clerk()).call(
        "POST", f"/api/internal/users/{user.user_id}/temporary-password", {"version": version})
    ev.step(page, 1)
    kept = can_login(new_api, user, user.password)
    ok = (response.status == 403 and "FORBIDDEN" in response.text() and kept
          and user_row(user.user_id).version == version and len(mails_to(user.email)) == mails)
    ev.expect(page, 1, ok, f"API {response.status} {response.text()[:120]}・版 {user_row(user.user_id).version}")


def test_IT_21_P11(page, new_api, make_user):
    ev = Evidence("IT-21", "P11")
    admin = make_user(["IT_ADMIN"])
    user = contact(make_user)
    api = new_api("internal", admin)
    api.call("POST", f"/api/internal/users/{user.user_id}/suspend",
             {"version": user_row(user.user_id).version, "suspended_on": psql("SELECT current_date")})
    ui_login(page, admin)
    mails = mail_count()
    results = []
    for user_id, version in ((str(uuid.uuid4()), 1), (user.user_id, user_row(user.user_id).version)):
        response = api.call("POST", f"/api/internal/users/{user_id}/temporary-password", {"version": version})
        results.append((response.status, response.json().get("code"), response.json().get("detail")))
    ev.step(page, 1)
    ok = all(r[0] == 404 and r[1] == "NOT_FOUND" and "見つかりません" in (r[2] or "") for r in results)
    ev.expect(page, 1, ok and mail_count() == mails, f"{results}・メール +{mail_count() - mails}")


def test_IT_21_P12(page, new_api, make_user):
    ev = Evidence("IT-21", "P12")
    admin = make_user(["IT_ADMIN"])
    user = contact(make_user)
    api = new_api("internal", admin)
    ui_login(page, admin)
    version, mails = user_row(user.user_id).version, len(mails_to(user.email))
    path = f"/api/internal/users/{user.user_id}/temporary-password"
    first = api.call("POST", path, {"version": version})
    second = api.call("POST", path, {"version": version})
    ev.step(page, 1)
    ok = (first.status == 200 and second.status == 409 and "VERSION_CONFLICT" in second.text()
          and user_row(user.user_id).version == version + 1 and len(mails_to(user.email)) == mails + 1)
    ev.expect(page, 1, ok, f"{first.status}・{second.status} {second.text()[:100]}・"
                           f"版 {user_row(user.user_id).version}・メール +{len(mails_to(user.email)) - mails}")


def test_IT_21_P13(new_page, make_user):
    ev = Evidence("IT-21", "P13")
    first, second = make_user(["IT_ADMIN"]), make_user(["IT_ADMIN"])
    user = contact(make_user)
    a, b = ui_login(new_page(), first), ui_login(new_page(), second)
    for p in (a, b):
        open_screen(p, "SC-22")
        select_user(p, user.login_id)
    version = user_row(user.user_id).version
    button(a, "仮のパスワードを発行").click()
    confirm_dialog(a)
    expect(a.get_by_text(screen_message("SC-22", "MSG-16"))).to_be_visible()
    button(b, "仮のパスワードを発行").click()
    confirm_dialog(b)
    ok, actual = sees(b, MESSAGES["VERSION_CONFLICT"])
    ev.step(b, 1)
    after = user_row(user.user_id).version
    ev.expect(b, 1, ok and after == version + 1, f"{actual}・版 {after}")


def test_IT_21_P14(page, new_api):
    ev = Evidence("IT-21", "P14")
    api = new_api("portal")
    open_screen(page, "SC-31", "portal")
    before, mails = log_count("true"), mail_count()
    results = []
    for number, login_id in enumerate(("", "a" * 255), 1):
        response = api.call("POST", "/api/auth/password-reset", {"login_id": login_id})
        results.append((response.status, response.json().get("code"), response.json().get("detail")))
        ev.step(page, number)
    message = MESSAGES["VALIDATION_ERROR"].rstrip("。")
    ok = all(r[0] == 400 and r[1] == "VALIDATION_ERROR" and message in (r[2] or "") for r in results)
    sent = mail_count() - mails
    ev.expect(page, 1, ok and sent == 0, f"{results}・メール +{sent} 通・操作記録 +{log_count('true') - before}")


def test_IT_21_P15(page, new_api, make_user):
    ev = Evidence("IT-21", "P15")
    user = contact(make_user)
    open_screen(page, "SC-11", "portal")
    response = new_api("portal").call("POST", "/api/auth/password",
                                      {"current_password": user.password, "new_password": NEW_PASSWORD})
    ev.step(page, 1)
    kept = can_login(new_api, user, user.password)
    ev.expect(page, 1, response.status == 401 and "UNAUTHENTICATED" in response.text() and kept,
              f"API {response.status} {response.text()[:120]}・前のパスワードでのログイン {'できる' if kept else 'できない'}")


def test_IT_21_P16(new_page, new_api, make_user, broken):
    ev = Evidence("IT-21", "P16")
    user = contact(make_user)
    pc = ui_login(new_page(), user)
    ui_login(new_page(), user)
    open_screen(pc, "SC-32", "portal")
    before = session_count(user.user_id)
    broken("operation_log")
    change_password(pc, user.password, NEW_PASSWORD)
    ok, actual = sees(pc, MESSAGES["OPERATION_LOG_FAILED"])
    ev.step(pc, 1)
    ev.expect(pc, 1, ok, actual)
    sessions = session_count(user.user_id)
    broken.restore()      # ログインも操作記録を書くので、確かめる前に外す
    changed = can_login(new_api, user, NEW_PASSWORD)
    kept = can_login(new_api, user, user.password)
    ev.expect(pc, 2, kept and not changed and (before, sessions) == (2, 2),
              f"前のパスワード {'でログインできる' if kept else 'でログインできない'}・セッション {before} → {sessions} 行")


def test_IT_21_P17(page, new_api, make_user):
    ev = Evidence("IT-21", "P17")
    admin = make_user(["IT_ADMIN"])
    user = contact(make_user)
    # 担当者のメールアドレスは DB で NOT NULL なので、「無い」は空の文字で作る
    psql(f"UPDATE medical_institution_contact c SET email = '' FROM app_user u "
         f"WHERE u.contact_no = c.contact_no AND u.user_id = {q(user.user_id)}")
    ui_login(page, admin)
    open_screen(page, "SC-22")
    version, mails = user_row(user.user_id).version, len(mails_to(user.email))
    select_user(page, user.login_id)
    button(page, "仮のパスワードを発行").click()
    with page.expect_response(lambda r: r.url.endswith("/temporary-password")) as caught:
        confirm_dialog(page)
    ok, actual = sees(page, screen_message("SC-22", "MSG-18"))
    ev.step(page, 1)
    status, code = caught.value.status, caught.value.json().get("code")
    ev.expect(page, 1, ok and status == 422 and code == "MAIL_NOT_REGISTERED"
              and user_row(user.user_id).version == version,
              f"API {status} {code}・{actual}・版 {user_row(user.user_id).version}")
    where = f"(user_id = {q(user.user_id)} OR login_id_input = {q(user.login_id)}) AND operation_type <> 'ログイン'"
    logged, mails = log_count(where), mail_count()
    with page.expect_response(lambda r: r.url.endswith("/api/auth/password-reset")) as caught:
        request_reset(page, user.login_id)
    shown, actual = sees(page, ACCEPTED)
    ev.step(page, 2)
    sent, added = mail_count() - mails, log_count(where) - logged
    ev.expect(page, 2, shown and caught.value.status == 202 and sent == 0 and added == 1,
              f"API {caught.value.status}・{actual}・メール {sent} 通・操作記録 +{added} 行")


def test_IT_21_P19(page, new_api, make_user, broken):
    ev = Evidence("IT-21", "P19")
    user = contact(make_user)
    ui_login(page, user)
    open_screen(page, "SC-32", "portal")
    where = f"user_id = {q(user.user_id)} AND operation_type = '変更'"
    logged = log_count(where)
    broken("operation_log", commit=True)
    with page.expect_response(lambda r: r.url.endswith("/api/auth/password")) as caught:
        change_password(page, user.password, NEW_PASSWORD)
    ev.step(page, 1)
    code = caught.value.json().get("code")
    added = log_count(where) - logged
    ev.expect(page, 1, caught.value.status == 500 and code == "INTERNAL_ERROR" and added == 0,
              f"API {caught.value.status} {code}・変更の操作記録 +{added} 行")
    broken.restore()
    works = can_login(new_api, user, NEW_PASSWORD)
    errors = [line for line in compose("logs", "--since", "2m", "api").splitlines() if "ERROR" in line]
    ev.step(page, 2)
    ev.expect(page, 2, works and bool(errors),
              f"新しいパスワードのログイン {'できる' if works else 'できない'}・API のログの ERROR {len(errors)} 行")


def test_IT_21_P20(new_page, new_api, make_user):
    ev = Evidence("IT-21", "P20")
    admin = make_user(["IT_ADMIN"])
    it = ui_login(new_page(), admin)
    open_screen(it, "SC-22")
    address = f"tantou-a7-{uuid.uuid4().hex[:6]}@example.test"
    field(it, "利用者区分").last.select_option(label="医療機関担当者")
    field(it, "ログイン ID").last.fill(address)
    field(it, "医療機関").last.fill("LOCAL001")
    field(it, "氏名").last.fill("架空 担当A7")
    field(it, "メールアドレス").last.fill(address)
    it.get_by_role("checkbox", name="医療機関注文", exact=True).check()
    button(it, "利用者を登録").click()
    expect(it.get_by_text("利用者を登録しました").first).to_be_visible()
    ev.step(it, 1)
    mine = new_page()
    first = mailed_password(address)
    fill_login(mine, address, first, "portal")
    expect(mine).to_have_url(re.compile(r"/password$"))
    notice, actual = sees(mine, MESSAGES["PASSWORD_CHANGE_REQUIRED"])
    ev.step(mine, 2)
    mine.goto(URLS["portal"] + route("SC-15"))
    expect(mine).to_have_url(re.compile(r"/password$"))
    api = new_api("portal", types.SimpleNamespace(login_id=address, password=first))
    response = api.call("POST", "/api/portal/orders", {"lines": []})
    ev.expect(mine, 1, notice and response.status == 403 and "PASSWORD_CHANGE_REQUIRED" in response.text(),
              f"{actual}・ほかの画面はパスワード変更へ戻る・API-010 {response.status} {response.json().get('code')}")


def test_IT_21_P21(page, new_api, make_user):
    ev = Evidence("IT-21", "P21")
    user = contact(make_user)
    api = new_api("portal")
    open_screen(page, "SC-31", "portal")
    mails, version = len(mails_to(user.email)), user_row(user.user_id).version
    responses = []
    for _ in range(6):
        r = api.call("POST", "/api/auth/password-reset", {"login_id": user.login_id})
        responses.append((r.status, r.text()))
    ev.step(page, 1)
    sent, after = len(mails_to(user.email)) - mails, user_row(user.user_id).version
    ok = len(set(responses)) == 1 and responses[0][0] == 202 and sent == 5 and after == version
    ev.expect(page, 1, ok, f"応答 {sorted({s for s, _ in responses})}・中身 {len(set(responses))} 通り・メール {sent} 通・版 {after}")


def test_IT_21_P23(page, make_user):
    ev = Evidence("IT-21", "P23")
    clerk = make_user(["SALES_ADMIN"])
    user = contact(make_user)
    for number, (person, side) in enumerate(((clerk, "internal"), (user, "portal")), 1):
        request_reset(page, person.login_id, side)
        expect(page.get_by_text(ACCEPTED)).to_be_visible()
    ev.step(page, 1)
    links = [reset_link(clerk.email), reset_link(user.email)]
    ev.step(page, 2)
    starts = [link.split("/password-reset")[0] for link in links]
    ev.expect(page, 1, starts == [URLS["internal"], URLS["portal"]], f"リンクの始まり {starts}")


def test_IT_21_P24(page, new_api, make_user):
    ev = Evidence("IT-21", "P24")
    admin = make_user(["IT_ADMIN"])
    user = contact(make_user)
    api = new_api("internal", admin)
    request_reset(page, user.login_id)
    expect(page.get_by_text(ACCEPTED)).to_be_visible()
    link = reset_link(user.email)
    issued = api.call("POST", f"/api/internal/users/{user.user_id}/temporary-password",
                      {"version": user_row(user.user_id).version})
    assert issued.status == 200, issued.text()
    temporary = mailed_password(user.email)
    old_count = len(mails_to(user.email))
    new_address = f"new-{uuid.uuid4().hex[:8]}@example.test"
    ui_login(page, admin)
    open_screen(page, "SC-22")
    select_user(page, user.login_id)
    field(page, "メールアドレス").last.fill(new_address)
    button(page, "利用者を変更").click()
    confirm_dialog(page)
    expect(page.get_by_text("利用者を変更しました")).to_be_visible()
    ev.step(page, 1)
    notices = len(mails_to(user.email)) - old_count
    ev.expect(page, 1, notices == 1, f"前のアドレス宛ての知らせ +{notices} 通")
    page.context.clear_cookies()
    page.goto(link)
    with page.expect_response(lambda r: r.url.endswith("/password-reset/confirm")) as caught:
        set_new_password(page, NEW_PASSWORD)
    ev.step(page, 2)
    code = caught.value.json().get("code")
    login = new_api("portal").call("POST", "/api/auth/local/login",
                                   {"login_id": user.login_id, "password": temporary})
    ev.step(page, 3)
    ev.expect(page, 2, code == "RESET_TOKEN_INVALID" and login.status == 401 and "LOGIN_FAILED" in login.text(),
              f"古いリンク {code}・仮のパスワードのログイン {login.status} {login.text()[:100]}")
