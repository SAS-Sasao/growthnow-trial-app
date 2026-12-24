"""起動の設定と、手元の認証の状態のロック(DB は要らない)。"""
from __future__ import annotations

import datetime as dt

import pytest

from growthnow_trial.adapter.auth import LocalIdentityProvider
from growthnow_trial.adapter.bootstrap import AdapterSettings, StartupError

ENV = {
    "APP_ENV": "local", "AUTH_MODE": "stub", "FILE_STORE_MODE": "stub", "MAIL_MODE": "stub",
    "EXTERNAL_IF_MODE": "stub", "PUBLIC_URL_INTERNAL": "http://127.0.0.1:15173",
    "PUBLIC_URL_PORTAL": "http://127.0.0.1:15174", "LOCAL_FILE_DIR": "f", "LOCAL_MAIL_DIR": "m",
    "LOCAL_USERS_FILE": "u.csv",
}


@pytest.mark.parametrize("app_env", ["", "poc", "production", "Local"])
@pytest.mark.parametrize("mode", ["AUTH_MODE", "FILE_STORE_MODE", "MAIL_MODE", "EXTERNAL_IF_MODE"])
def test_手元の代わりはlocal以外で選べない(app_env, mode):
    env = {**ENV, "APP_ENV": app_env, "AUTH_MODE": "cognito", "FILE_STORE_MODE": "s3", "MAIL_MODE": "ses",
           "EXTERNAL_IF_MODE": "sftp", mode: "stub"}
    with pytest.raises(StartupError):
        AdapterSettings.from_env(env)


def test_指定の無いモードは本番の実装():
    env = {k: v for k, v in ENV.items() if not k.endswith("_MODE")}
    assert AdapterSettings.from_env(env).modes == {
        "AUTH_MODE": "cognito", "FILE_STORE_MODE": "s3", "MAIL_MODE": "ses", "EXTERNAL_IF_MODE": "sftp"}


def test_設定の文字列表現にDBのパスワードを出さない():
    settings = AdapterSettings.from_env({**ENV, "PGPASSWORD": "kakuu-db-1", "PGPASSWORD_PURGE": "kakuu-db-2"})
    assert "kakuu-db" not in repr(settings)


@pytest.fixture
def provider(tmp_path):
    return LocalIdentityProvider(
        users_file=tmp_path / "users.csv", file_dir=tmp_path / "files", mail_dir=tmp_path / "mail",
        public_urls={"社員": "http://127.0.0.1:15173"},
        clock=lambda: dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc))


@pytest.mark.parametrize("inner", ["status", "find_reset_token", "disable_account"])
def test_状態のロックを入れ子にすると固まらずに失敗する(provider, inner):
    args = {"status": ("a",), "find_reset_token": ("t",), "disable_account": ("a",)}[inner]
    with provider._locked():
        with pytest.raises(RuntimeError):
            getattr(provider, inner)(*args)
    provider.disable_account("a")  # 失敗の後もロックは使える


def test_再設定のリンクで新しいパスワードを決められる(provider, tmp_path):
    provider.create_account("kakuu01", "kakuu01@example.invalid", "Kakuu-Temp-2027x")
    provider.request_password_reset("kakuu01", email="kakuu01@example.invalid", user_type="社員")
    mail = sorted((tmp_path / "mail").glob("*.eml"))[-1].read_text(encoding="utf-8")
    token = mail.split("token=")[1].split()[0]
    provider.set_new_password(token, "Kakuu-pass-2027")
    assert provider.find_reset_token(token) is None
    assert provider.authenticate("kakuu01", "Kakuu-pass-2027").login_id == "kakuu01"


@pytest.mark.parametrize("login_id", ["kakuu01", "nobody"])
def test_登録の有無でハッシュの計算と状態の書き込みの回数が変わらない(provider, monkeypatch, login_id):
    from growthnow_trial.adapter.auth import local
    from growthnow_trial.application.common import BusinessError

    provider.create_account("kakuu01", "kakuu01@example.invalid", "Kakuu-Temp-2027x")
    calls = {"hash": 0, "write": 0}

    def counted(name, inner):
        def wrapper(*args):
            calls[name] += 1
            return inner(*args)
        return wrapper

    monkeypatch.setattr(local, "_scrypt", counted("hash", local._scrypt))
    monkeypatch.setattr(provider, "_write", counted("write", provider._write))
    with pytest.raises(BusinessError) as raised:
        provider.authenticate(login_id, "chigau-password")
    assert raised.value.code == "LOGIN_FAILED"
    assert calls == {"hash": 1, "write": 1}
