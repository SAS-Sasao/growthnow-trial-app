"""FN-050 新しいパスワードの設定（API-103。specs/unit/sales/FN-050.yaml）。"""
from __future__ import annotations

from support import assert_error
from password_support import (BAD_TOKEN, INTERNAL, LOG_FAILED, POLICY, assert_not_password, assert_password,
                              confirm, fail_logins, heal_operation_log, hospital, issue_link, password_of)

NEW = "Kakuu-pass-2027"


def _ready(env):
    user = hospital(env)
    return user, issue_link(env, user)


def _set_ok(env, user, token, password):
    response = confirm(env, user, token, password)
    assert response.status_code == 204, response.text


def _rejected(env, user, token, password):
    assert_error(confirm(env, user, token, password), 422, "PASSWORD_POLICY_VIOLATION", POLICY)


def test_UT_1369_29分59秒のリンクは使えて全セッションが消える(env, db):
    user, token = _ready(env)
    env.clock.advance(minutes=29, seconds=59)
    env.login(user)
    env.login(user)
    assert len(db.sessions(user.user_id)) == 2
    _set_ok(env, user, token, NEW)
    assert db.sessions(user.user_id) == []
    assert_password(env, user, NEW)


def test_UT_1370_30分ちょうどのリンクは使えない(env, db):
    user, token = _ready(env)
    env.clock.advance(minutes=30)
    assert_error(confirm(env, user, token, NEW), 422, "RESET_TOKEN_INVALID", BAD_TOKEN)
    assert_password(env, user, user.code)
    assert_not_password(env, user, NEW)


def test_UT_1371_使ったリンクは2回目は使えない(env, db):
    user, token = _ready(env)
    env.clock.advance(minutes=5)
    _set_ok(env, user, token, NEW)
    assert_error(confirm(env, user, token, "Kakuu-pass-2030"), 422, "RESET_TOKEN_INVALID", BAD_TOKEN)
    assert_password(env, user, NEW)
    assert_not_password(env, user, "Kakuu-pass-2030")


def test_UT_1372_11文字は断りリンクは使える(env, db):
    user, token = _ready(env)
    _rejected(env, user, token, password_of(11))
    assert_password(env, user, user.code)
    assert_not_password(env, user, password_of(11))
    _set_ok(env, user, token, NEW)


def test_UT_1373_12文字は設定できる(env, db):
    user, token = _ready(env)
    _set_ok(env, user, token, password_of(12))
    assert_password(env, user, password_of(12))


def test_UT_1374_64文字は設定できる(env, db):
    user, token = _ready(env)
    _set_ok(env, user, token, password_of(64))
    assert_password(env, user, password_of(64))


def test_UT_1375_65文字は断りリンクは使える(env, db):
    user, token = _ready(env)
    _rejected(env, user, token, password_of(65))
    assert_password(env, user, user.code)
    _set_ok(env, user, token, NEW)


def test_UT_1376_一覧の語とログインIDを含む値と今の値は断る(env, db):
    user, token = _ready(env)
    _set_ok(env, user, token, "Kakuu-pass-2025")
    token = issue_link(env, user)
    for value in ("password1234", "xx-" + user.login_id, "Kakuu-pass-2025"):
        _rejected(env, user, token, value)
    assert_password(env, user, "Kakuu-pass-2025")


def test_UT_1377_操作記録を書けなければパスワードは変わらない(env, db):
    user, token = _ready(env)
    db.break_operation_log()
    assert_error(confirm(env, user, token, NEW), 500, "OPERATION_LOG_FAILED", LOG_FAILED)
    assert env.spy.called("set_new_password") == []
    heal_operation_log(db)
    assert_password(env, user, user.code)
    assert_not_password(env, user, NEW)


def test_UT_1451_ロック中でも設定するとすぐログインできる(env, db):
    user = hospital(env)
    fail_logins(env, user, 5)
    token = issue_link(env, user)
    _set_ok(env, user, token, "Kakuu-pass-2029")
    # 回数が 0 に戻っていれば、4 回失敗しても正しい値で入れる
    fail_logins(env, user, 4)
    assert_password(env, user, "Kakuu-pass-2029")


def test_UT_1506_認証の仕組みが失敗したら全部戻しリンクは使える(env, db):
    user, token = _ready(env)
    env.login(user)
    logs = len(db.logs())
    env.spy.fail("set_new_password")
    assert_error(confirm(env, user, token, NEW), 500, "INTERNAL_ERROR", INTERNAL)
    assert len(db.logs()) == logs
    assert db.user(user.user_id)["version"] == 1
    assert len(db.sessions(user.user_id)) == 1
    env.spy.heal()
    assert_password(env, user, user.code)
    _set_ok(env, user, token, NEW)
