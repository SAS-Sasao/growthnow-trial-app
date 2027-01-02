"""毎晩の自動の試験のうち、画面の試験だけで読む pytest の部品（docker/e2e-ci-env.sh が PYTEST_PLUGINS に入れる）。試験は直さない。

操作記録照会は、条件に合う記録が 1,000 件を超えると一覧を出さない（FN-043）。既定の条件は今日の分なので、
上限を確かめる試験（IT-18 P12）が 1,001 行を残すと、後で既定のまま画面を開く試験に行が出ない。
試験のファイルを始めるたびに、操作記録を新しい KEEP 行だけにして、前のファイルが残した量に左右されないようにする。
"""
from __future__ import annotations

import pathlib
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
KEEP = 100      # 前のファイルが残す行。選ぶ行が要る試験のために、0 にはしない
SQL = ("DELETE FROM operation_log WHERE log_no <= "
       f"(SELECT log_no FROM operation_log ORDER BY log_no DESC LIMIT 1 OFFSET {KEEP})")
_seen: set = set()
_deleted: list = []


def trim() -> int:
    """消した行の数。app の利用者は操作記録を消せない（docker/db/20-grants.sql）ので、DB の管理者で消す。"""
    done = subprocess.run(
        ["docker", "compose", "exec", "-T", "db", "sh", "-c",
         'psql -U postgres -d "${POSTGRES_DB:-growthnow}" -v ON_ERROR_STOP=1 -At'],
        input=SQL, cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, f"操作記録を片付けられない: {done.stderr}"
    return int(done.stdout.split()[-1])     # "DELETE 件数"


@pytest.hookimpl(tryfirst=True)     # ファイルの中の fixture より先
def pytest_runtest_setup(item):
    if item.path not in _seen:
        _seen.add(item.path)
        _deleted.append(trim())


def pytest_terminal_summary(terminalreporter):
    terminalreporter.write_line(f"操作記録の片付け: {len(_deleted)} ファイルの前に回し、{sum(_deleted)} 行を消した")
