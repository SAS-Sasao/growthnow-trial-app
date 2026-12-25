"""FN-042 手元の代わりの認証の仕組みと組み立て（specs/unit/sales/FN-042.yaml）。"""
from __future__ import annotations

import logging

import pytest

from support import assert_error, assert_ok, reset_token, user_path


def test_UT_1437_本番の構成には手元のログインの口が無い(env):
    env.add_user("jimu01", ["SALES_ADMIN"])
    env.use_cognito()
    response = env.client().post("/api/auth/local/login", json={"login_id": "jimu01", "password": "123456"})
    assert response.status_code == 404, response.text


def test_UT_1440_同じログインIDが重なると起動を止める(env, caplog):
    provider = env.local_provider()
    provider.create_account("jimu01", "jimu01@example.invalid", "Kakuu-Temp-2027x")
    env.add_to_users_file("jimu01")
    from growthnow_trial.adapter.bootstrap import StartupError

    with caplog.at_level(logging.DEBUG), pytest.raises(StartupError) as raised:
        env.local_provider()
    assert "jimu01" in caplog.text + str(raised.value)


def test_UT_1513_メールアドレスを変える前の再設定のリンクは使えない(env, db):
    admin = env.add_user("it01", ["IT_ADMIN"])
    user = env.add_user("byoin01", ["HOSPITAL_ORDER"], email="old@example.test")
    api = env.login(admin)
    accepted = env.client("医療機関担当者").post("/api/auth/password-reset",
                                           json={"login_id": "byoin01"})
    assert_ok(accepted, 202)
    token = reset_token(env.mails()[-1])
    env.clock.advance(minutes=5)
    assert_ok(api.put(user_path(user.user_id), json={"version": 1, "contact": {"email": "new@example.test"}}))
    response = env.client("医療機関担当者").post("/api/auth/password-reset/confirm",
                                           json={"token": token, "new_password": "Kakuu-pass-2027"})
    assert_error(response, 422, "RESET_TOKEN_INVALID",
                 "このリンクは期限が切れたか、もう使われています。もう一度申し込んでください")
    assert_ok(env.local_login(env.client("医療機関担当者"), "byoin01", user.code))
