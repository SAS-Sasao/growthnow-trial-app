"""FN-050 再設定の申込（API-102。specs/unit/sales/FN-050.yaml）。"""
from __future__ import annotations

import json

from support import URL_PORTAL, assert_error, reset_token
from password_support import (BYOIN, INTERNAL, LOG_FAILED, confirm, errors_logged, hospital, issue_link,
                              request_reset)


def _send(env, user, times):
    for _ in range(times):
        issue_link(env, user)
        env.clock.advance(minutes=1)


def test_UT_1364_登録のある利用者には30分1回のリンクのメールを1通(env, db):
    user = hospital(env)
    response = request_reset(env, BYOIN)
    assert response.status_code == 202, response.text
    mails = env.mails()
    assert len(mails) == 1, mails
    assert BYOIN in mails[0] and URL_PORTAL in mails[0]
    logs = db.logs()
    assert len(logs) == 1, logs
    assert (logs[0]["user_id"], logs[0]["result"]) == (user.user_id, "成功")
    assert user.code not in (logs[0]["operation_detail"] or "")
    token = reset_token(mails[0])
    env.clock.advance(minutes=30)
    assert_error(confirm(env, user, token, "Kakuu-pass-2027"), 422, "RESET_TOKEN_INVALID")


def test_UT_1365_登録の無いIDと停止した利用者にも同じ応答でメールは送らない(env, db):
    hospital(env)
    env.add_user("byoin02@example.test", ["HOSPITAL_ORDER"], status="停止", suspended_on="2027-09-01")
    registered = request_reset(env, BYOIN)
    assert registered.status_code == 202, registered.text
    sent = len(env.mails())
    assert sent == 1
    for login_id in ("nobody@example.test", "byoin02@example.test"):
        response = request_reset(env, login_id)
        assert response.status_code == 202, (login_id, response.text)
        assert response.json() == registered.json(), login_id
    assert len(env.mails()) == sent


def test_UT_1366_ログインIDは254文字まで(env, db):
    ok = "x" * (254 - len("@example.test")) + "@example.test"
    assert len(ok) == 254
    assert request_reset(env, ok).status_code == 202
    for bad in ("x" + ok, ""):
        assert_error(request_reset(env, bad), 400, "VALIDATION_ERROR",
                     "入力に誤りがあります。印の付いた欄を直してください")


def test_UT_1367_操作記録を書けなければ認証の仕組みに頼まない(env, db):
    hospital(env)
    env.app
    db.break_operation_log()
    assert_error(request_reset(env, BYOIN), 500, "OPERATION_LOG_FAILED", LOG_FAILED)
    assert env.spy.called("request_password_reset") == []
    assert env.mails() == []


def test_UT_1368_続けて2回の申込は同じ202で版もセッションも変わらない(env, db):
    user = hospital(env)
    env.login(user)
    users = db.count("app_user")
    logs = len(db.logs())
    first = request_reset(env, BYOIN)
    second = request_reset(env, BYOIN)
    assert (first.status_code, second.status_code) == (202, 202), (first.text, second.text)
    assert first.json() == second.json()
    assert db.count("app_user") == users
    assert db.user(user.user_id)["version"] == 1
    assert len(db.logs()) == logs + 2
    assert len(db.sessions(user.user_id)) == 1


def test_UT_1450_メールの無い利用者と登録の無いIDは送らずに記録を残す(env, db):
    user = env.add_user("jimu01", ["SALES_ADMIN"], email=None)
    first = request_reset(env, "jimu01", "社員")
    second = request_reset(env, "nobody", "社員")
    assert (first.status_code, second.status_code) == (202, 202), (first.text, second.text)
    assert first.json() == second.json()
    assert env.mails() == []
    logs = db.logs()
    assert [r["user_id"] for r in logs] == [user.user_id, None], logs
    assert logs[1]["login_id_input"] == "nobody"


def test_UT_1498_1時間の5通目は送る(env, db):
    user = hospital(env)
    _send(env, user, 4)
    response = request_reset(env, BYOIN)
    assert response.status_code == 202, response.text
    assert len(env.mails()) == 5
    assert db.user(user.user_id)["version"] == 1


def test_UT_1499_1時間の6通目は送らず同じ応答(env, db):
    user = hospital(env)
    _send(env, user, 4)
    fifth = request_reset(env, BYOIN)
    assert len(env.mails()) == 5
    env.clock.advance(minutes=1)
    logs = len(db.logs())
    sixth = request_reset(env, BYOIN)
    assert (fifth.status_code, sixth.status_code) == (202, 202), sixth.text
    assert sixth.json() == fifth.json()
    assert len(env.mails()) == 5
    assert len(db.logs()) == logs + 1
    assert db.user(user.user_id)["version"] == 1


def test_UT_1086_認証の仕組みの失敗は応答に出さない(env, db, caplog):
    user = hospital(env)
    env.add_user("byoin02@example.test", ["HOSPITAL_ORDER"])
    succeeded = request_reset(env, "byoin02@example.test")
    assert succeeded.status_code == 202, succeeded.text
    sent = len(env.mails())
    env.spy.fail("request_password_reset")
    caplog.clear()
    response = request_reset(env, BYOIN)
    assert response.status_code == 202, response.text
    assert response.json() == succeeded.json()
    assert INTERNAL not in json.dumps(response.json(), ensure_ascii=False)
    assert len(env.mails()) == sent
    assert len(errors_logged(caplog)) == 1, errors_logged(caplog)
    assert db.user(user.user_id)["version"] == 1
