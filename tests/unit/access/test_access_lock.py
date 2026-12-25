"""FN-051 ログイン失敗ロック・解除（specs/unit/sales/FN-051.yaml）。

UT-1394〜1397 は仕様の対象が LoginLockPolicy.decide だが、引数と戻りの形が設計に無いので、
手元のログイン（API-113）の応答で確かめる。
"""
from __future__ import annotations

import types
import uuid

from support import assert_error, assert_ok
from password_support import (CONFLICT, FORBIDDEN, INTERNAL, LOG_FAILED, NOT_FOUND, WRONG, assert_locked,
                              assert_password, clerk, fail_logins, heal_operation_log, hospital, it_admin,
                              try_login, unlock)


def _locked_at_ten(env):
    user = hospital(env)
    env.clock.set("2027-10-01T09:59:00+09:00")
    fail_logins(env, user, 4)
    env.clock.set("2027-10-01T10:00:00+09:00")
    fail_logins(env, user, 1)
    return user


def _locked(env, version=2):
    user = hospital(env, version=version)
    api = env.login(it_admin(env))
    fail_logins(env, user, 5)
    return user, api


def test_UT_1394_4回の失敗ではロックしない(env, db):
    user = hospital(env)
    fail_logins(env, user, 4)
    assert_password(env, user, user.code)


def test_UT_1395_5回の失敗は15分ロックする(env, db):
    user = _locked_at_ten(env)
    env.clock.set("2027-10-01T10:00:01+09:00")
    assert_locked(env, user)


def test_UT_1396_14分59秒はロック中で15分ちょうどは入れる(env, db):
    user = _locked_at_ten(env)
    env.clock.set("2027-10-01T10:14:59+09:00")
    assert_locked(env, user)
    env.clock.set("2027-10-01T10:15:00+09:00")
    assert_password(env, user, user.code)


def test_UT_1397_成功で続けての回数は0に戻る(env, db):
    user = hospital(env)
    fail_logins(env, user, 4)
    assert_password(env, user, user.code)
    fail_logins(env, user, 1)
    assert_password(env, user, user.code)


def test_UT_1398_解除するとすぐログインできて記録は1件(env, db):
    user, api = _locked(env)
    logs = len(db.logs())
    body = assert_ok(unlock(api, user.user_id, 2))
    assert (body["locked"], body["version"]) == (False, 3)
    assert len(db.logs()) == logs + 1
    # 回数が 0 に戻っていれば、4 回失敗しても正しい値で入れる
    fail_logins(env, user, 4)
    assert_password(env, user, user.code)


def test_UT_1399_ロックしていない利用者の解除は回数を変えない(env, db):
    user = hospital(env, version=2)
    api = env.login(it_admin(env))
    fail_logins(env, user, 3)
    logs = len(db.logs())
    body = assert_ok(unlock(api, user.user_id, 2))
    assert (body["locked"], body["version"]) == (False, 3)
    assert len(db.logs()) == logs + 1
    fail_logins(env, user, 2)
    assert_locked(env, user)


def test_UT_1400_版が違えばロックは解けない(env, db):
    user, api = _locked(env, version=3)
    assert_error(unlock(api, user.user_id, 2), 409, "VERSION_CONFLICT", CONFLICT)
    assert env.spy.called("unlock") == []
    assert db.user(user.user_id)["version"] == 3
    assert_locked(env, user)


def test_UT_1401_続けて2回の解除は2回目が版の違い(env, db):
    user, api = _locked(env)
    assert assert_ok(unlock(api, user.user_id, 2))["version"] == 3
    assert_error(unlock(api, user.user_id, 2), 409, "VERSION_CONFLICT", CONFLICT)
    assert db.user(user.user_id)["version"] == 3


def test_UT_1402_営業事務は解除できない(env, db):
    user = hospital(env, version=2)
    api = env.login(clerk(env))
    fail_logins(env, user, 5)
    assert_error(unlock(api, user.user_id, 2), 403, "FORBIDDEN", FORBIDDEN)
    assert env.spy.called("unlock") == []
    assert db.user(user.user_id)["version"] == 2
    assert_locked(env, user)


def test_UT_1403_無い利用者は404で何も変えない(env, db):
    api = env.login(it_admin(env))
    logs = len(db.logs())
    assert_error(unlock(api, str(uuid.uuid4()), 1), 404, "NOT_FOUND", NOT_FOUND)
    assert env.spy.called("unlock") == []
    assert len(db.logs()) == logs


def test_UT_1404_操作記録を書けなければ解除を頼まない(env, db):
    user, api = _locked(env)
    db.break_operation_log()
    assert_error(unlock(api, user.user_id, 2), 500, "OPERATION_LOG_FAILED", LOG_FAILED)
    assert env.spy.called("unlock") == []
    assert db.user(user.user_id)["version"] == 2
    heal_operation_log(db)
    assert_locked(env, user)


def test_UT_1453_登録の無いIDは何回失敗してもLOGIN_FAILED(env, db):
    users = db.count("app_user")
    nobody = types.SimpleNamespace(login_id="nobody", user_type="社員")
    for _ in range(6):
        assert_error(try_login(env, nobody, WRONG), 401, "LOGIN_FAILED", "ログインできませんでした")
    logs = db.logs()
    assert [(r["user_id"], r["login_id_input"]) for r in logs] == [(None, "nobody")] * 6, logs
    assert db.count("app_user") == users


def test_UT_1508_認証の仕組みが失敗したらロックは解けない(env, db):
    user, api = _locked(env)
    logs = len(db.logs())
    env.spy.fail("unlock")
    assert_error(unlock(api, user.user_id, 2), 500, "INTERNAL_ERROR", INTERNAL)
    assert db.user(user.user_id)["version"] == 2
    assert len(db.logs()) == logs
    env.spy.heal()
    assert_locked(env, user)
