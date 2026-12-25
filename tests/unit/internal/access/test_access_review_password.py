"""ログインの失敗のロックと、パスワードの再設定・変更の細部（FN-050・051。DC-178・DC-188）。"""
from __future__ import annotations

from review_fixtures import access_db_name, db, env  # noqa: F401  fixture

from password_support import WRONG, clerk, confirm, fail_logins, hospital, issue_link, request_reset, try_login
from support import assert_error, assert_ok

NEW = "Kakuu-pass-2027"


def change(api, current, new=NEW):
    return api.post("/api/auth/password", json={"current_password": current, "new_password": new})


def test_ログインの5回目の失敗でロックになったら本人のセッションを全部消す(env, db):
    user = clerk(env)
    env.login(user)
    env.login(user)
    fail_logins(env, user, 4)
    assert len(db.sessions(user.user_id)) == 2
    before = len(db.logs())

    assert_error(try_login(env, user, WRONG), 401, "LOGIN_FAILED")

    added = db.logs()[before:]
    assert [(r["operation_type"], r["result"], r["user_id"]) for r in added] == [("ログイン", "拒否", user.user_id)]
    assert db.sessions(user.user_id) == []


def test_再設定の申込では版が変わらず再設定が済むと版が1増える(env, db):
    user = hospital(env)
    token = issue_link(env, user)
    assert db.user(user.user_id)["version"] == 1

    assert_ok(confirm(env, user, token, NEW), 204)

    assert db.user(user.user_id)["version"] == 2


def test_パスワードの変更が済むと利用者の版が1増える(env, db):
    user = clerk(env)
    api = env.login(user)
    assert db.user(user.user_id)["version"] == 1

    assert_ok(change(api, user.code), 204)

    assert db.user(user.user_id)["version"] == 2


def test_パスワードの変更の5回目の誤りで操作記録が1件残る(env, db):
    user = clerk(env)
    api = env.login(user)
    for _ in range(4):
        assert_error(change(api, WRONG), 422, "CURRENT_PASSWORD_MISMATCH")
    before = len(db.logs())

    assert_error(change(api, WRONG), 423, "ACCOUNT_LOCKED")

    added = db.logs()[before:]
    assert [r["user_id"] for r in added] == [user.user_id], added


def test_再設定の申込は登録の有無で認証の部品の書き込みの回数が同じ(env, monkeypatch):
    user = hospital(env)
    env.app
    provider = env.spy._inner
    writes = []
    original = provider._write

    def counted(state):
        writes.append(1)
        return original(state)

    monkeypatch.setattr(provider, "_write", counted)

    assert_ok(request_reset(env, user.login_id), 202)
    registered = len(writes)
    assert_ok(request_reset(env, "inai@example.test"), 202)
    unregistered = len(writes) - registered

    assert registered >= 1
    assert unregistered == registered, f"登録あり {registered} 回・登録なし {unregistered} 回"
