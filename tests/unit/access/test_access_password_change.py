"""FN-050 パスワードの変更（API-104。specs/unit/sales/FN-050.yaml）。"""
from __future__ import annotations

from support import assert_error, assert_ok
from password_support import (INTERNAL, LOCKED, LOG_FAILED, POLICY, WRONG, assert_not_password, assert_password,
                              change, clerk, errors_logged, fail_logins, heal_operation_log, password_of)

NEW = "Kakuu-pass-2028"
MISMATCH = "今のパスワードが違います"


def _changed(api, current, new):
    response = change(api, current, new)
    assert response.status_code == 204, response.text


def test_UT_1378_今のセッションを残してほかを消す(env, db):
    user = clerk(env)
    current, other1, other2 = env.login(user), env.login(user), env.login(user)
    assert len(db.sessions(user.user_id)) == 3
    _changed(current, user.code, NEW)
    assert len(db.sessions(user.user_id)) == 1
    for other in (other1, other2):
        assert_error(other.get("/api/internal/me"), 401, "UNAUTHENTICATED")
    assert_ok(current.get("/api/internal/me"))
    assert_password(env, user, NEW)


def test_UT_1379_今のパスワードが違えば何も変えない(env, db):
    user = clerk(env)
    api = env.login(user)
    env.login(user)
    assert_error(change(api, WRONG, NEW), 422, "CURRENT_PASSWORD_MISMATCH", MISMATCH)
    assert len(db.sessions(user.user_id)) == 2
    assert_password(env, user, user.code)


def test_UT_1380_11文字には変えられない(env, db):
    user = clerk(env)
    api = env.login(user)
    assert_error(change(api, user.code, password_of(11)), 422, "PASSWORD_POLICY_VIOLATION", POLICY)
    assert_password(env, user, user.code)
    assert_not_password(env, user, password_of(11))


def test_UT_1381_12文字に変えられる(env, db):
    user = clerk(env)
    _changed(env.login(user), user.code, password_of(12))
    assert_password(env, user, password_of(12))


def test_UT_1382_64文字に変えられる(env, db):
    user = clerk(env)
    _changed(env.login(user), user.code, password_of(64))
    assert_password(env, user, password_of(64))


def test_UT_1383_65文字には変えられない(env, db):
    user = clerk(env)
    api = env.login(user)
    assert_error(change(api, user.code, password_of(65)), 422, "PASSWORD_POLICY_VIOLATION", POLICY)
    assert_password(env, user, user.code)


def test_UT_1384_今と同じ値には変えられない(env, db):
    user = clerk(env)
    api = env.login(user)
    _changed(api, user.code, NEW)
    assert_error(change(api, NEW, NEW), 422, "PASSWORD_POLICY_VIOLATION", POLICY)
    assert_password(env, user, NEW)


def test_UT_1385_ログインしていなければ401で何も変えない(env, db):
    user = clerk(env)
    response = change(env.client(), user.code, NEW)
    assert_error(response, 401, "UNAUTHENTICATED", "ログインの期限が切れました。ログインし直してください")
    assert env.spy.called("change_password") == []
    assert db.logs() == []
    assert db.user(user.user_id)["version"] == 1
    assert env.mails() == []
    assert_password(env, user, user.code)


def test_UT_1386_操作記録を書けなければパスワードは変わらない(env, db):
    user = clerk(env)
    api = env.login(user)
    db.break_operation_log()
    assert_error(change(api, user.code, NEW), 500, "OPERATION_LOG_FAILED", LOG_FAILED)
    assert env.spy.called("change_password") == []
    heal_operation_log(db)
    assert_password(env, user, user.code)
    assert_not_password(env, user, NEW)


def test_UT_1387_認証の仕組みが失敗したら記録もセッションの削除も戻す(env, db):
    user = clerk(env)
    api = env.login(user)
    env.login(user)
    logs = len(db.logs())
    env.spy.fail("change_password")
    assert_error(change(api, user.code, NEW), 500, "INTERNAL_ERROR", INTERNAL)
    assert len(db.logs()) == logs
    assert len(db.sessions(user.user_id)) == 2
    env.spy.heal()
    assert_password(env, user, user.code)
    assert_not_password(env, user, NEW)


def test_UT_1452_コミットの失敗は認証の側の変更を残して500(env, db, caplog):
    user = clerk(env)
    api = env.login(user)
    db.fail_commit_on("operation_log")
    caplog.clear()
    assert_error(change(api, user.code, NEW), 500, "INTERNAL_ERROR", INTERNAL)
    assert len(errors_logged(caplog)) == 1, errors_logged(caplog)
    db.execute("DROP FUNCTION IF EXISTS test_fail_commit() CASCADE")
    assert_password(env, user, NEW)


def test_UT_1500_今のパスワードの誤りはログインの失敗と同じ回数に数える(env, db):
    user = clerk(env)
    api = env.login(user)
    fail_logins(env, user, 3)
    assert_error(change(api, WRONG, NEW), 422, "CURRENT_PASSWORD_MISMATCH", MISMATCH)
    assert len(db.sessions(user.user_id)) == 1
    # 4 回目に数えたので、次の 1 回でロックする
    assert_error(change(api, WRONG, NEW), 423, "ACCOUNT_LOCKED", LOCKED)


def test_UT_1501_5回目の誤りはロックしてセッションを全部消す(env, db):
    user = clerk(env)
    api = env.login(user)
    env.login(user)
    fail_logins(env, user, 4)
    assert len(db.sessions(user.user_id)) == 2
    assert_error(change(api, WRONG, NEW), 423, "ACCOUNT_LOCKED", LOCKED)
    assert db.sessions(user.user_id) == []
    env.clock.advance(minutes=15)
    assert_password(env, user, user.code)
