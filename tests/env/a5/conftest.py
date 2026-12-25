"""手元の環境の試験の fixture。

- schema_db: 一時の DB を作って db/schema.sql を流し、終わりに消す（PG* の環境変数でつなぐ。管理者の利用者で）
- psql: psql を呼ぶ形（環境の変数 PSQL で差し替えられる。既定は psql。手元に psql が無いときは
  `PSQL="docker exec -i -e DB_A5_READER_PASSWORD -e APP_ENV <試験の DB のコンテナ> psql -U <管理者>"` のように渡す）
"""
from __future__ import annotations

import os
import pathlib
import shlex
import shutil
import subprocess
import uuid

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]


def require_pg() -> None:
    if not os.environ.get("PGHOST"):
        pytest.fail("試験の DB が無い。PGHOST・PGPORT・PGUSER・PGPASSWORD・PGDATABASE を付けて回す")


@pytest.fixture(scope="module")
def schema_db():
    import psycopg

    require_pg()
    name = f"env_ut_{os.getpid()}_{uuid.uuid4().hex[:6]}"
    with psycopg.connect(autocommit=True, connect_timeout=5) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    try:
        with psycopg.connect(dbname=name, autocommit=True) as conn:
            conn.execute((ROOT / "db/schema.sql").read_text(encoding="utf-8"))
        yield name
    finally:
        with psycopg.connect(autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


@pytest.fixture
def psql():
    """SQL の文書を psql に標準入力で渡して流す。戻り値は subprocess.CompletedProcess。"""
    base = shlex.split(os.environ.get("PSQL", "psql"))
    if shutil.which(base[0]) is None:
        pytest.skip("psql が無い。環境の変数 PSQL で psql の呼び方を渡す（tests/env/a5/conftest.py の説明）")

    def run(dbname: str, sql_text: str, env: dict[str, str]) -> subprocess.CompletedProcess:
        return subprocess.run([*base, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", dbname, "-f", "-"],
                              input=sql_text, text=True, capture_output=True, env={**os.environ, **env}, timeout=60)

    return run
