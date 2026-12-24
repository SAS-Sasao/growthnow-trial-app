"""FN-042 ログイン・ログアウト（specs/unit/sales/FN-042.yaml）。

本番の認証の戻り（API-078・082）は FakeCognito（support.py）で起こす。画面に出す文は画面の側なので、
ここでは戻り先に付ける理由の印（コード）までを確かめる。
"""
from __future__ import annotations

import pytest

from support import assert_error, assert_ok, ts

LOCKED_MESSAGE = "ログインに続けて失敗したため、15 分間ログインできません"
BEFORE = "2027-10-01T09:00:00+09:00"


def assert_back_to_login(response, code):
    """302 でログインの画面へ理由の印を付けて戻す。"""
    assert response.status_code == 302, (response.status_code, response.text)
    assert code in response.headers["location"], response.headers["location"]


def assert_to_password_change(location):
    assert "password" in location, location


def fail_login_times(provider, login_id, times=5):
    """手元の代わりの認証の仕組みで、違うパスワードを続けて入れる。"""
    for _ in range(times):
        try:
            provider.authenticate(login_id, "000000-wrong")
        except Exception:  # noqa: BLE001  失敗の伝え方は実装による。ロックの確認は応答で行う
            pass


def test_UT_766_署名の合わないトークンはLOGIN_FAILED(env, db):
    user = env.add_user("jimu01", ["SALES_ADMIN"], last_login_at=ts(BEFORE))
    env.use_cognito()
    env.clock.set("2027-10-02T10:00:00+09:00")
    caller = env.client()
    response = caller.get("/api/internal/auth/callback", params={"code": "bad-signature", "state": "s"})
    assert_back_to_login(response, "LOGIN_FAILED")
    assert db.sessions() == []
    assert db.user(user.user_id)["last_login_at"] == ts(BEFORE)


def test_UT_767_停止した社員はACCOUNT_SUSPENDED(env, db):
    user = env.add_user("user10@example.invalid", ["SALES_ADMIN"], user_id="U0010", employee_no="E000000010",
                        status="停止")
    env.use_cognito()
    _, response = env.callback(user)
    assert_back_to_login(response, "ACCOUNT_SUSPENDED")
    assert db.sessions() == []


def test_UT_768_期限の切れたトークンはLOGIN_FAILED(env, db):
    env.add_user("byoin01@example.test", ["HOSPITAL_ORDER"], contact_no="MC0000000001")
    env.use_cognito()
    caller = env.client("医療機関担当者")
    response = caller.get("/api/portal/auth/callback", params={"code": "expired-token", "state": "s"})
    assert_back_to_login(response, "LOGIN_FAILED")
    assert db.sessions() == []


def test_UT_769_停止した医療機関担当者はACCOUNT_SUSPENDED(env, db):
    user = env.add_user("byoin02@example.test", ["HOSPITAL_ORDER"], user_id="U0102", contact_no="MC0000000002",
                        status="停止")
    env.use_cognito()
    _, response = env.callback(user)
    assert_back_to_login(response, "ACCOUNT_SUSPENDED")
    assert db.sessions() == []


def test_UT_784_医療機関担当者のログインはセッションと範囲と操作記録(env, db):
    user = env.add_user("byoin03@example.test", ["HOSPITAL_ORDER"], user_id="U0103", contact_no="MC0000000003",
                        institution="H000000001")
    env.use_cognito()
    env.clock.set("2027-10-02T10:00:00+09:00")
    caller, response = env.callback(user)
    assert response.status_code == 302, response.text
    assert "LOGIN_FAILED" not in response.headers["location"]
    assert len(db.sessions("U0103")) == 1
    me = assert_ok(caller.get("/api/portal/me"))
    assert me["institution_code"] == "H000000001"
    assert db.user("U0103")["last_login_at"] == ts("2027-10-02T10:00:00+09:00")
    logs = db.logs("ログイン")
    assert [(r["user_id"], r["result"]) for r in logs] == [("U0103", "成功")]


def test_UT_956_社内のログインで操作記録を書けないと戻してログインの画面へ(env, db):
    user = env.add_user("user01@example.invalid", ["SALES_ADMIN"], user_id="U0001", last_login_at=ts(BEFORE))
    env.use_cognito()
    env.clock.set("2027-10-02T10:00:00+09:00")
    db.break_operation_log()
    _, response = env.callback(user)
    assert_back_to_login(response, "OPERATION_LOG_FAILED")
    assert db.sessions() == []
    assert db.user("U0001")["last_login_at"] == ts(BEFORE)


def test_UT_957_社内のログアウトで操作記録を書けないとログインしたまま(env, db):
    user = env.add_user("user01@example.invalid", ["SALES_ADMIN"], user_id="U0001")
    caller = env.login(user)
    logged = db.count("operation_log")
    db.break_operation_log()
    response = caller.post("/api/internal/auth/logout", json={"reason": "操作"})
    assert_error(response, 500, "OPERATION_LOG_FAILED")
    assert len(db.sessions("U0001")) == 1
    assert db.count("operation_log") == logged
    assert_ok(caller.get("/api/internal/me"))


def test_UT_958_医療機関のログインで操作記録を書けないと戻してログインの画面へ(env, db):
    user = env.add_user("byoin03@example.test", ["HOSPITAL_ORDER"], user_id="U0103", last_login_at=ts(BEFORE))
    env.use_cognito()
    env.clock.set("2027-10-02T10:00:00+09:00")
    db.break_operation_log()
    _, response = env.callback(user)
    assert_back_to_login(response, "OPERATION_LOG_FAILED")
    assert db.sessions() == []
    assert db.user("U0103")["last_login_at"] == ts(BEFORE)


def test_UT_959_医療機関のログアウトで操作記録を書けないとログインしたまま(env, db):
    user = env.add_user("byoin03@example.test", ["HOSPITAL_ORDER"], user_id="U0103")
    caller = env.login(user)
    logged = db.count("operation_log")
    db.break_operation_log()
    response = caller.post("/api/portal/auth/logout", json={"reason": "操作"})
    assert_error(response, 500, "OPERATION_LOG_FAILED")
    assert len(db.sessions("U0103")) == 1
    assert db.count("operation_log") == logged


def _locked_callback(env, db, user):
    provider = env.use_cognito()._inner
    fail_login_times(provider, user.login_id)
    env.clock.advance(minutes=14, seconds=59)
    _, response = env.callback(user)
    assert_back_to_login(response, "ACCOUNT_LOCKED")
    assert db.sessions() == []


def test_UT_1338_社内のロックは14分59秒でもログインできない(env, db):
    _locked_callback(env, db, env.add_user("sys02", ["IT_ADMIN"]))


def test_UT_1340_医療機関のロックは14分59秒でもログインできない(env, db):
    _locked_callback(env, db, env.add_user("byoin01", ["HOSPITAL_ORDER"]))


def _temporary_password_callback(env, db, user, me_path):
    password = "Kakuu-Temp-2027x"
    provider = env.use_cognito()._inner
    provider.create_account(user.login_id, user.email, password)
    caller, response = env.callback(user, password=password)
    assert response.status_code == 302, response.text
    assert_to_password_change(response.headers["location"])
    sessions = db.sessions(user.user_id)
    assert [s["password_change_required"] for s in sessions] == [True]
    me = assert_ok(caller.get(me_path))
    assert me["password_change_required"] is True


def test_UT_1339_社内の仮のパスワードはパスワード変更の画面へ(env, db):
    user = env.add_user("sys02", ["IT_ADMIN"], in_users_file=False)
    _temporary_password_callback(env, db, user, "/api/internal/me")


def test_UT_1341_医療機関の仮のパスワードはパスワード変更の画面へ(env, db):
    user = env.add_user("byoin01", ["HOSPITAL_ORDER"], in_users_file=False)
    _temporary_password_callback(env, db, user, "/api/portal/me")


# ---------------------------------------------------------------- 手元のログイン（API-113）
def test_UT_1431_手元のログインは行き先とCookieを返す(env, db):
    user = env.add_user("jimu01", ["SALES_ADMIN"])
    caller = env.client()
    response = env.local_login(caller, "jimu01", user.code)
    body = assert_ok(response)
    assert body["redirect_to"]
    assert "sid_internal" in response.headers.get("set-cookie", "")
    assert [s["password_change_required"] for s in db.sessions(user.user_id)] == [False]


@pytest.mark.parametrize("login_id,password", [("jimu01", "999999"), ("nobody", "123456")],
                         ids=["確認コードが違う", "登録の無いログインID"])
def test_UT_1432_手元のログインの失敗はLOGIN_FAILED(env, db, login_id, password):
    env.add_user("jimu01", ["SALES_ADMIN"])
    response = env.local_login(env.client(), login_id, password)
    assert_error(response, 401, "LOGIN_FAILED", "ログインできませんでした")
    assert db.sessions() == []
    if login_id == "nobody":
        rows = [r for r in db.logs() if r["login_id_input"] == "nobody"]
        assert len(rows) == 1
        assert rows[0]["user_id"] is None


def test_UT_1433_ロック中は正しい確認コードでも423(env, db):
    user = env.add_user("jimu01", ["SALES_ADMIN"])
    caller = env.client()
    for _ in range(5):
        env.local_login(caller, "jimu01", "999999")
    response = env.local_login(caller, "jimu01", user.code)
    assert_error(response, 423, "ACCOUNT_LOCKED", LOCKED_MESSAGE)
    assert db.sessions() == []


def test_UT_1434_停止した利用者はACCOUNT_SUSPENDED(env, db):
    user = env.add_user("jimu01", ["SALES_ADMIN"], status="停止")
    response = env.local_login(env.client(), "jimu01", user.code)
    assert_error(response, 403, "ACCOUNT_SUSPENDED", "この利用者は止まっています")
    assert db.sessions() == []


def test_UT_1435_手元のログインで操作記録を書けないと戻す(env, db):
    user = env.add_user("jimu01", ["SALES_ADMIN"], last_login_at=ts(BEFORE))
    env.clock.set("2027-10-02T10:00:00+09:00")
    caller = env.client()
    db.break_operation_log()
    response = env.local_login(caller, "jimu01", user.code)
    assert_error(response, 500, "OPERATION_LOG_FAILED")
    assert db.sessions() == []
    assert db.user(user.user_id)["last_login_at"] == ts(BEFORE)


def test_UT_1436_ログインIDが空はVALIDATION_ERROR(env, db):
    env.add_user("jimu01", ["SALES_ADMIN"])
    response = env.local_login(env.client(), "", "123456")
    assert_error(response, 400, "VALIDATION_ERROR")
    assert db.sessions() == []
    assert db.logs() == []


def test_UT_1482_停止した利用者でも確認コードが違えば停止の案内を出さない(env, db):
    env.add_user("jimu01", ["SALES_ADMIN"], status="停止")
    response = env.local_login(env.client(), "jimu01", "999999")
    assert_error(response, 401, "LOGIN_FAILED", "ログインできませんでした")
    assert "止まっています" not in response.text
    assert db.sessions() == []


def _temporary_password_login(env, db, at):
    user = env.add_user("byoin01", ["HOSPITAL_ORDER"], in_users_file=False)
    password = "Kakuu-Temp-2027x"
    env.clock.set("2027-10-01T09:00:00+09:00")
    env.app
    env.spy.create_account("byoin01", user.email, password)
    env.clock.set(at)
    response = env.local_login(env.client("医療機関担当者"), "byoin01", password)
    return user, response


def test_UT_1483_仮のパスワードは7日の1秒前まで使える(env, db):
    user, response = _temporary_password_login(env, db, "2027-10-08T08:59:59+09:00")
    body = assert_ok(response)
    assert_to_password_change(body["redirect_to"])
    assert [s["password_change_required"] for s in db.sessions(user.user_id)] == [True]


def test_UT_1484_仮のパスワードは7日ちょうどで使えない(env, db):
    _, response = _temporary_password_login(env, db, "2027-10-08T09:00:00+09:00")
    assert_error(response, 401, "LOGIN_FAILED", "ログインできませんでした")
    assert db.sessions() == []


def test_UT_1486_ログアウトは使っているセッションだけを消す(env, db):
    user = env.add_user("user01@example.invalid", ["SALES_ADMIN"], user_id="U0001")
    a = env.login(user)
    b = env.login(user)
    assert len(db.sessions("U0001")) == 2
    response = a.post("/api/internal/auth/logout", json={"reason": "操作"})
    assert response.status_code == 204, response.text
    assert len(db.sessions("U0001")) == 1
    assert_ok(b.get("/api/internal/me"))
    assert_error(a.get("/api/internal/me"), 401, "UNAUTHENTICATED")


def test_UT_1514_メールアドレスを変える前の仮のパスワードは使えない(env, db):
    admin = env.add_user("it01", ["IT_ADMIN"])
    user = env.add_user("byoin01", ["HOSPITAL_ORDER"], in_users_file=False, email="old@example.test")
    password = "Kakuu-Temp-2027x"
    env.app
    env.spy.create_account("byoin01", "old@example.test", password)
    api = env.login(admin)
    assert_ok(api.put(f"/api/internal/users/{user.user_id}",
                      json={"version": 1, "contact": {"email": "new@example.test"}}))
    response = env.local_login(env.client("医療機関担当者"), "byoin01", password)
    assert_error(response, 401, "LOGIN_FAILED", "ログインできませんでした")
    assert db.sessions(user.user_id) == []
