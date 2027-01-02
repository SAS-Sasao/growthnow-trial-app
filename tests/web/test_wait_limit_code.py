"""返事を待つ上限を過ぎたときの、知らせ方の分け方（src/web/shared/screen/WaitLimit.ts）。ブラウザも DB も使わない。"""
from __future__ import annotations

import json
import pathlib
import subprocess

import pytest

PLACE = pathlib.Path(__file__).resolve().parents[2] / "src/web/shared/screen/WaitLimit.ts"


def run(expression):
    script = f"const m = await import({json.dumps(PLACE.as_uri())}); console.log(JSON.stringify({expression}));"
    done = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, timeout=30, check=False)
    assert done.returncode == 0, done.stderr[:400]
    return json.loads(done.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("method,path,code", [
    ("GET", "/api/internal/products", "INTERNAL_ERROR"),
    ("POST", "/api/auth/local/login", "INTERNAL_ERROR"),
    ("POST", "/api/internal/auth/logout", "INTERNAL_ERROR"),
    ("POST", "/api/portal/auth/logout", "INTERNAL_ERROR"),
    ("POST", "/api/internal/products", "NO_REPLY"),
    ("PUT", "/api/internal/products/P1", "NO_REPLY"),
    ("POST", "/api/auth/password", "NO_REPLY"),
    ("POST", "/api/auth/password-reset/confirm", "NO_REPLY"),
])
def test_済んだか分からない操作だけを_別に知らせる(method, path, code):
    assert run(f"m.lateCode({json.dumps(method)}, {json.dumps(path)})") == code


def test_文の秒数は_待つ上限と同じ():
    limit, *texts = run("[m.WAIT_LIMIT_MS, m.NO_REPLY_TEXT, m.NO_REPLY_PASSWORD]")
    assert all(f"{limit // 1000} 秒" in text for text in texts)
