"""手元の手順書（docker/README.md）の「変えたパスワードを初めのコードに戻す」が、書いてあるとおりに動く。

手順書の命令の中身を取り出し、本物の手元の認証（LocalIdentityProvider）が書いたファイルに当てる。Docker は使わない。
"""
from __future__ import annotations

import datetime as dt
import os
import pathlib
import re
import subprocess
import sys

import pytest

from growthnow_trial.adapter.auth.local import LocalIdentityProvider
from growthnow_trial.application.common import BusinessError
from growthnow_trial.domain.access.lock import LOCK_PERIOD, MAX_FAILURES

ROOT = pathlib.Path(__file__).resolve().parents[2]
HEADING = "### 変えたパスワードを初めのコードに戻す・ログインできないとき"
ME, OTHER = "a@example.com", "b@example.com"
CODE, CHANGED = "123456", "changed-for-test-1"
NOW = dt.datetime(2027, 1, 2, 9, 0, tzinfo=dt.timezone.utc)


def section() -> str:
    text = (ROOT / "docker/README.md").read_text(encoding="utf-8")
    assert HEADING in text, "手順書に節が無い"
    return re.split(r"\n#{2,3} ", text.split(HEADING, 1)[1])[0]


@pytest.fixture
def provider(tmp_path):
    users = tmp_path / "users.csv"
    users.write_text(f"login_id,code\n{ME},{CODE}\n{OTHER},{CODE}\n", encoding="utf-8")
    made = LocalIdentityProvider(users_file=users, file_dir=tmp_path / "files", mail_dir=tmp_path / "mail", public_urls={}, clock=lambda: NOW)
    made.load_users()
    for who in (ME, OTHER):
        made.change_password(who, CODE, CHANGED)
    return made


def put_back(tmp_path, login_id):
    found = re.search(r"python - \S+ <<'PY'\n(.*?)\nPY\n", section(), re.S)
    assert found, "手順書に命令が無い"
    return subprocess.run([sys.executable, "-", login_id], input=found[1], env={**os.environ, "LOCAL_FILE_DIR": str(tmp_path / "files")},
                          capture_output=True, text=True, timeout=30, check=False)


def test_書いてある命令で_その人だけが初めのコードに戻る(provider, tmp_path):
    done = put_back(tmp_path, ME)
    assert done.returncode == 0, done.stderr
    assert provider.authenticate(ME, CODE).login_id == ME
    assert provider.authenticate(OTHER, CHANGED).login_id == OTHER


def test_ロックも一緒に解ける(provider, tmp_path):
    for _ in range(MAX_FAILURES):
        with pytest.raises(BusinessError):
            provider.authenticate(ME, "wrong")
    with pytest.raises(BusinessError) as locked:
        provider.authenticate(ME, CHANGED)
    assert locked.value.code == "ACCOUNT_LOCKED"
    assert put_back(tmp_path, ME).returncode == 0
    assert provider.authenticate(ME, CODE).login_id == ME


def test_一度も変えていない人では_何も変えずにそう言う(provider, tmp_path):
    before = provider.state_file.read_text(encoding="utf-8")
    done = put_back(tmp_path, "c@example.com")
    assert done.returncode != 0 and "c@example.com" in done.stderr
    assert provider.state_file.read_text(encoding="utf-8") == before


def test_回数と時間は_アプリの決まりと同じ():
    text = section()
    assert f"{MAX_FAILURES} 回" in text and f"{int(LOCK_PERIOD.total_seconds() // 60)} 分" in text
