"""毎晩の画面の試験で読む部品（docker/e2e_ci_plugin.py）の確かめ。

操作記録照会は、条件に合う記録が 1,000 件を超えると一覧を出さない（FN-043）。上限を確かめる試験が 1,001 行を残すので、
部品は試験のファイルを始めるたびに古い操作記録を消す。DB は使わず、消す文は SQLite に当てる。
"""
from __future__ import annotations

import importlib.util
import pathlib
import sqlite3
import types

ROOT = pathlib.Path(__file__).resolve().parents[2]


def load():
    spec = importlib.util.spec_from_file_location("e2e_ci_plugin_under_test", ROOT / "docker/e2e_ci_plugin.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def kept(plugin, count):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE operation_log (log_no INTEGER PRIMARY KEY)")
    db.executemany("INSERT INTO operation_log VALUES (?)", [(n,) for n in range(1, count + 1)])
    db.execute(plugin.SQL)
    return [n for (n,) in db.execute("SELECT log_no FROM operation_log ORDER BY log_no")]


def test_新しい100行だけを残す():
    plugin = load()
    assert kept(plugin, 1001) == list(range(902, 1002))
    assert kept(plugin, 101) == list(range(2, 102))


def test_100行までは消さない():
    plugin = load()
    assert kept(plugin, 100) == list(range(1, 101))
    assert kept(plugin, 0) == []


def test_試験のファイルごとに1回だけ消す(monkeypatch):
    plugin = load()
    calls = []
    monkeypatch.setattr(plugin, "trim", lambda: calls.append(1) or 0)
    for name in ("test_a.py", "test_a.py", "test_b.py", "test_a.py"):
        plugin.pytest_runtest_setup(types.SimpleNamespace(path=pathlib.Path(name)))
    assert len(calls) == 2
