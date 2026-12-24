"""セッションと Cookie の細部（DC-188）、起動のときの利用者の一覧の確認（DC-101）。"""
from __future__ import annotations

import pytest

from review_fixtures import access_db_name, db, env  # noqa: F401  fixture

from password_support import clerk
from support import URL_PORTAL, assert_error, assert_ok, session_hash


def test_同じブラウザでログインし直すと前のセッションの行が消える(env, db):
    user = clerk(env)
    browser = env.login(user)
    first = browser.cookies.get("sid_internal")

    assert_ok(env.local_login(browser, user.login_id, user.code))

    second = browser.cookies.get("sid_internal")
    assert second != first
    assert [r["session_hash"] for r in db.sessions(user.user_id)] == [session_hash(second)]


def test_両方が使うAPIを医療機関向けのOriginで呼び社内のCookieしか無ければ401(env):
    user = clerk(env)
    api = env.login(user)

    response = api.post("/api/auth/password", origin=URL_PORTAL,
                        json={"current_password": user.code, "new_password": "Kakuu-pass-2027"})

    assert_error(response, 401, "UNAUTHENTICATED")


def test_利用者の一覧のファイルが無ければ起動を止める(env):
    from growthnow_trial.adapter.bootstrap import StartupError

    env.users_file.unlink()

    with pytest.raises(StartupError):
        env.assemble()


@pytest.mark.parametrize("code", ["12345", "1234567", "abcdef", "12 456", "１２３４５６"],
                         ids=["5桁", "7桁", "英字", "空白入り", "全角の数字"])
def test_利用者の一覧のcodeが6桁の数字でなければ起動を止める(env, code):
    from growthnow_trial.adapter.bootstrap import StartupError

    env.add_to_users_file("jimu01", code)

    with pytest.raises(StartupError):
        env.assemble()
