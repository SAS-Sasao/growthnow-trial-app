"""sales/access の単体テストの fixture。補助の中身は support.py。

- access_db_name: 一時の DB を作って db/schema.sql を流し、終わりに消す（PG* の環境変数でつなぐ）
- db: 全部の表を空にして基本の行（BATCH・営業所・役割 15 個・請求先・医療機関 2 件）を入れた Db
- env: 組み立てた app・呼び出し口・時計・利用者の足し方（support.Env）
"""
from __future__ import annotations

import os
import uuid

import pytest

import support


@pytest.fixture(scope="session")
def access_db_name():
    import psycopg

    support.require_pg()
    name = f"access_ut_{os.getpid()}_{uuid.uuid4().hex[:6]}"
    with psycopg.connect(autocommit=True, connect_timeout=5) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    try:
        with psycopg.connect(dbname=name, autocommit=True) as conn:
            conn.execute((support.ROOT / "db/schema.sql").read_text(encoding="utf-8"))
        yield name
    finally:
        with psycopg.connect(autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


@pytest.fixture
def db(access_db_name, monkeypatch):
    import psycopg

    monkeypatch.setenv("PGDATABASE", access_db_name)
    with psycopg.connect(dbname=access_db_name, autocommit=True) as conn:
        conn.execute("SET lock_timeout = '10s'")
        handle = support.Db(conn)
        handle.reset()
        yield handle


@pytest.fixture
def env(db, tmp_path, monkeypatch):
    environment = support.Env(db, tmp_path)
    # 設定を os.environ から読む実装にもそろうように、同じ値を環境の変数にも置く
    for key, value in environment.environ().items():
        if os.environ.get(key) != value:
            monkeypatch.setenv(key, value)
    yield environment
