"""FN-050・051 の単体テストの補助（共通の補助は support.py）。"""
from __future__ import annotations

import logging
import re

from support import assert_error, assert_ok, reset_token

LOG_FAILED = "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください"
INTERNAL = "システムの中で誤りが起きました。時間をおいてもう一度操作してください"
POLICY = "このパスワードは使えません"
CONFLICT = "他の人が先に更新しました。読み直してから、もう一度操作してください"
LOCKED = "ログインに続けて失敗したため、15 分間ログインできません"
BAD_TOKEN = "このリンクは期限が切れたか、もう使われています。もう一度申し込んでください"
FORBIDDEN = "この操作をする権限がありません"
NOT_FOUND = "見つかりません"
BYOIN = "byoin01@example.test"
WRONG = "Kakuu-wrong-0000"


def password_of(length: int) -> str:
    """一覧に無く、ログイン ID を含まない length 文字の値。"""
    value = ("Kq7-zvm-Pd29" * 8)[:length]
    assert len(value) == length
    return value


def hospital(env, **kwargs):
    return env.add_user(BYOIN, ["HOSPITAL_ORDER"], **kwargs)


def clerk(env, login_id="jimu01", **kwargs):
    return env.add_user(login_id, ["SALES_ADMIN"], **kwargs)


def it_admin(env):
    return env.add_user("it01", ["IT_ADMIN"])


def try_login(env, user, password):
    return env.local_login(env.client(user.user_type), user.login_id, password)


def assert_password(env, user, password):
    assert_ok(try_login(env, user, password))


def assert_not_password(env, user, password):
    assert_error(try_login(env, user, password), 401, "LOGIN_FAILED")


def assert_locked(env, user, password=None):
    assert_error(try_login(env, user, password or user.code), 423, "ACCOUNT_LOCKED", LOCKED)


def fail_logins(env, user, times):
    """違うパスワードで times 回ログインする（成功しないことだけ確かめる）。"""
    for _ in range(times):
        response = try_login(env, user, WRONG)
        assert response.status_code in (401, 423), response.text


def request_reset(env, login_id, side="医療機関担当者"):
    return env.client(side).post("/api/auth/password-reset", json={"login_id": login_id})


def issue_link(env, user) -> str:
    """再設定を申し込んで、届いたメールのリンクの値を返す。"""
    before = len(env.mails())
    response = request_reset(env, user.login_id, user.user_type)
    assert response.status_code == 202, response.text
    mails = env.mails()
    assert len(mails) == before + 1, mails
    return reset_token(mails[-1])


def confirm(env, user, token, new_password):
    return env.client(user.user_type).post("/api/auth/password-reset/confirm",
                                           json={"token": token, "new_password": new_password})


def change(api, current, new):
    return api.post("/api/auth/password", json={"current_password": current, "new_password": new})


def temporary_password(api, user_id, version):
    return api.post(f"/api/internal/users/{user_id}/temporary-password", json={"version": version})


def unlock(api, user_id, version):
    return api.post(f"/api/internal/users/{user_id}/unlock", json={"version": version})


def heal_operation_log(db):
    db.execute("DROP FUNCTION IF EXISTS test_fail_operation_log() CASCADE")


def errors_logged(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]


def login_with_temporary_password(env, user, mail: str):
    """案内のメールの中の 16 文字の並びのうち、ログインできる 1 つでログインした呼び出し口を返す。"""
    found = re.findall(r"(?<![!-~])[!-~]{16}(?![!-~])", mail)
    candidates = [c for c in dict.fromkeys(found)
                  if c != "quoted-printable" and "://" not in c and not re.search(r"@example\.", c)]
    assert candidates, "メールに 16 文字の仮のパスワードが無い: " + mail
    for candidate in candidates[:4]:
        api = env.client(user.user_type)
        if env.local_login(api, user.login_id, candidate).status_code == 200:
            return api
    raise AssertionError("仮のパスワードでログインできない: " + mail)
