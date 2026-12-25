"""FN-050 仮のパスワードの発行（API-105。specs/unit/sales/FN-050.yaml）。"""
from __future__ import annotations

import dataclasses
import uuid

from support import assert_error, assert_ok
from password_support import (CONFLICT, FORBIDDEN, INTERNAL, LOG_FAILED, NOT_FOUND, clerk, hospital, it_admin,
                              login_with_temporary_password, temporary_password)


def _setup(env, version=3):
    target = hospital(env, version=version)
    return target, env.login(it_admin(env))


def test_UT_1388_発行するとメール1通でセッションは消え最初は変更を求める(env, db):
    target, api = _setup(env)
    env.login(target)
    body = assert_ok(temporary_password(api, target.user_id, 3))
    assert body["version"] == 4
    assert db.user(target.user_id)["version"] == 4
    assert db.sessions(target.user_id) == []
    mails = env.mails()
    assert len(mails) == 1, mails
    first = login_with_temporary_password(env, target, mails[0])
    assert [s["password_change_required"] for s in db.sessions(target.user_id)] == [True]
    assert_error(first.get("/api/portal/orders"), 403, "PASSWORD_CHANGE_REQUIRED")


def test_UT_1389_版が違えば発行せずセッションも消さない(env, db):
    target, api = _setup(env, version=4)
    env.login(target)
    assert_error(temporary_password(api, target.user_id, 3), 409, "VERSION_CONFLICT", CONFLICT)
    assert env.spy.called("issue_temporary_password") == []
    assert env.mails() == []
    assert len(db.sessions(target.user_id)) == 1
    assert db.user(target.user_id)["version"] == 4


def test_UT_1390_続けて2回送ると2回目は版の違い(env, db):
    target, api = _setup(env)
    assert assert_ok(temporary_password(api, target.user_id, 3))["version"] == 4
    assert_error(temporary_password(api, target.user_id, 3), 409, "VERSION_CONFLICT", CONFLICT)
    assert len(env.mails()) == 1


def test_UT_1391_営業事務とパスワードを持たない利用者は発行できない(env, db):
    target = clerk(env, "jimu02")
    api = env.login(clerk(env))
    assert_error(temporary_password(api, target.user_id, 1), 403, "FORBIDDEN", FORBIDDEN)
    assert env.spy.called("issue_temporary_password") == []

    # 本番の構成。認証の仕組みは、対象の社内の利用者のパスワードを持たないと答える
    it = it_admin(env)
    spy = env.use_cognito()
    inner_status = spy._inner.status

    def status(login_id):
        result = inner_status(login_id)
        if login_id != target.login_id:
            return result
        if isinstance(result, dict):
            return {**result, "password_managed": False}
        return dataclasses.replace(result, password_managed=False)

    spy.status = status
    api, response = env.callback(it)
    assert response.status_code == 302, response.text
    assert_error(temporary_password(api, target.user_id, 1), 403, "FORBIDDEN", FORBIDDEN)
    assert spy.called("issue_temporary_password") == []
    assert env.mails() == []
    assert db.user(target.user_id)["version"] == 1


def test_UT_1392_停止した利用者と無い利用者は404(env, db):
    stopped = env.add_user("byoin02@example.test", ["HOSPITAL_ORDER"], status="停止", suspended_on="2027-09-01")
    api = env.login(it_admin(env))
    for user_id in (stopped.user_id, str(uuid.uuid4())):
        assert_error(temporary_password(api, user_id, 1), 404, "NOT_FOUND", NOT_FOUND)
    assert env.spy.called("issue_temporary_password") == []
    assert env.mails() == []


def test_UT_1393_操作記録を書けなければ発行しない(env, db):
    target, api = _setup(env)
    db.break_operation_log()
    assert_error(temporary_password(api, target.user_id, 3), 500, "OPERATION_LOG_FAILED", LOG_FAILED)
    assert env.spy.called("issue_temporary_password") == []
    assert db.user(target.user_id)["version"] == 3
    assert env.mails() == []


def test_UT_1449_メールの無い利用者には発行しない(env, db):
    target = clerk(env, email=None, version=3)
    api = env.login(it_admin(env))
    assert_error(temporary_password(api, target.user_id, 3), 422, "MAIL_NOT_REGISTERED",
                 "メールアドレスが登録されていないため、案内を送れません")
    assert env.spy.called("issue_temporary_password") == []
    assert db.user(target.user_id)["version"] == 3


def test_UT_1507_認証の仕組みが失敗したら全部戻す(env, db):
    target, api = _setup(env)
    env.login(target)
    env.spy.fail("issue_temporary_password")
    assert_error(temporary_password(api, target.user_id, 3), 500, "INTERNAL_ERROR", INTERNAL)
    assert db.user(target.user_id)["version"] == 3
    assert len(db.sessions(target.user_id)) == 1
    assert env.mails() == []
