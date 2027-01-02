"""起動の前のポートの確かめ（docker/check-ports.sh）。ポートも Docker も Windows も使わず、偽の道具を PATH の先に置いて動かす。

WSL から Windows への呼び出しは、一時的に失敗することがある。見られないことを「使われている」とも「空いている」とも言わず、
「確かめられなかった」と出して続ける（使われていれば、コンテナの起動がエラーで止まる）。
"""
from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
PORTS = {"DB_PORT": "15432", "API_PORT": "18000", "WEB_INTERNAL_PORT": "15173", "WEB_PORTAL_PORT": "15174"}
UNKNOWN = "確かめられなかった"

# 呼ばれた回数を数え、始めの FAILS 回は WSL の呼び出しの失敗と同じ形（標準エラーに 1 行・終わりの値 1）で終わる
POWERSHELL = """#!/bin/bash
echo call >> "$CALLS"
if [ "$(wc -l < "$CALLS")" -le "$FAILS" ]; then echo '<3>WSL (1 - ) ERROR: UtilAcceptVsock:271: accept4 failed 110' >&2; exit 1; fi
case "$*" in *"-LocalPort $WINDOWS_USES "*) printf '127.0.0.1 PID=10 other\\r\\n';; esac
"""
SS = """#!/bin/bash
case "$*" in *":$LINUX_USES") echo "LISTEN 0 128 127.0.0.1:$LINUX_USES";; esac
"""
DOCKER = """#!/bin/bash
case "$1" in
  ps) case "$*" in *com.docker.compose*) printf '%s' "$OWN";; esac;;
  port) exit 1;;
esac
"""


@pytest.fixture
def check(tmp_path):
    fakes = tmp_path / "bin"
    fakes.mkdir()
    (tmp_path / "docker").mkdir()
    shutil.copy(ROOT / "docker/check-ports.sh", tmp_path / "docker/check-ports.sh")

    def run(*, fails=0, windows_uses="", linux_uses="", own="", windows=True):
        tools = {"ss": SS, "docker": DOCKER, **({"powershell.exe": POWERSHELL} if windows else {})}
        for name, text in tools.items():
            (fakes / name).write_text(text, encoding="utf-8")
            (fakes / name).chmod(0o755)
        calls = tmp_path / "calls"
        calls.write_text("", encoding="utf-8")
        env = {**os.environ, **PORTS, "PATH": f"{fakes}:/usr/bin:/bin", "CALLS": str(calls), "FAILS": str(fails),
               "WINDOWS_USES": windows_uses or "なし", "LINUX_USES": linux_uses or "なし", "OWN": own}
        done = subprocess.run(["bash", str(tmp_path / "docker/check-ports.sh")], env=env, capture_output=True, text=True,
                              timeout=30, check=False)
        return types.SimpleNamespace(code=done.returncode, text=done.stdout + done.stderr,
                                     calls=len(calls.read_text(encoding="utf-8").splitlines()))

    return run


def test_空いていれば_0_で終わる(check):
    done = check()
    assert (done.code, done.calls) == (0, 4), done.text
    assert "ポートは空いている" in done.text and UNKNOWN not in done.text


def test_windowsの呼び出しが_1_回だけ失敗したら_やり直して確かめ終える(check):
    done = check(fails=1)
    assert (done.code, done.calls) == (0, 5), done.text
    assert "ポートは空いている" in done.text and UNKNOWN not in done.text
    assert "accept4" not in done.text                       # 続けられる失敗の記号を見せない


def test_windowsの側を確かめられなければ_そう出して続ける(check):
    done = check(fails=99)
    assert done.code == 0, done.text
    assert done.calls == 2, "やり直しは 1 回だけで、ほかのポートでも待たせない"
    assert UNKNOWN in done.text and "Windows" in done.text
    assert "ポートは空いている" not in done.text              # 見ていない所を空いていると言わない


@pytest.mark.parametrize("fails", [0, 1])
def test_windowsで使われていれば_何が使っているかを出して止める(check, fails):
    done = check(fails=fails, windows_uses="18000")
    assert done.code == 1, done.text
    assert "ポート 18000 は使われている" in done.text and "[Windows] 127.0.0.1 PID=10 other" in done.text


def test_windowsの側を確かめられなくても_linuxで使われていれば止める(check):
    done = check(fails=99, linux_uses="15174")
    assert done.code == 1, done.text
    assert "ポート 15174 は使われている" in done.text and "[Linux]" in done.text


def test_windowsの無い所では_今までどおり(check):
    done = check(windows=False)
    assert (done.code, done.calls) == (0, 0), done.text
    assert "ポートは空いている" in done.text and UNKNOWN not in done.text


def test_確かめの途中でコンテナが消えても_理由を言わずに終わらない(check):
    """docker port は、一覧を取った後に止まったコンテナでは失敗する。"""
    done = check(own="abc123")
    assert done.code == 0, done.text
    assert "ポートは空いている" in done.text
