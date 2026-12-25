"""DB を見るだけの利用者 a5_reader（A5:SQL などの道具から手元の DB を見るため。docker/db/30-a5-reader.sql）。

- 手元（APP_ENV=local）のときだけ作る。ほかの環境では作らない
- 全部の表を読める。ただし認証の情報を持つ session 表（セッション ID ハッシュ）は読めない
- 書けない（INSERT・UPDATE・DELETE・TRUNCATE・表を作る）
- 何度流してもよい（今ある DB のボリュームに後から足すため）
- アプリの利用者（app_user）には足さない（DB の利用者だけ）
"""
from __future__ import annotations

import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SQL = ROOT / "docker/db/30-a5-reader.sql"
HIDDEN = {"session"}  # 認証の情報を持つので a5_reader から外す表
PW = "a5-test-only"


def _role_exists(conn, name: str) -> bool:
    return conn.execute("select 1 from pg_roles where rolname = %s", (name,)).fetchone() is not None


@pytest.fixture(scope="module")
def reader_db(schema_db):
    """schema_db に a5_reader の SQL を流す。試験の前に無かった利用者は終わりに消す。"""
    import psycopg

    with psycopg.connect(autocommit=True) as admin:
        made_owner = not _role_exists(admin, "app_owner")
        if made_owner:  # 本物の初期化では 05-roles.sql が作る
            admin.execute("CREATE ROLE app_owner NOLOGIN")
        had_reader = _role_exists(admin, "a5_reader")
    yield schema_db
    with psycopg.connect(autocommit=True) as admin:
        for name in (["a5_reader"] if not had_reader else []) + (["app_owner"] if made_owner else []):
            for db in admin.execute("select datname from pg_database where datallowconn").fetchall():
                with psycopg.connect(dbname=db[0], autocommit=True) as c:
                    c.execute(f'DROP OWNED BY "{name}"')
            admin.execute(f'DROP ROLE IF EXISTS "{name}"')


def run_sql(psql, dbname: str, app_env: str):
    return psql(dbname, SQL.read_text(encoding="utf-8"), {"APP_ENV": app_env, "DB_A5_READER_PASSWORD": PW})


def connect_as_reader(dbname: str):
    import psycopg

    return psycopg.connect(dbname=dbname, user="a5_reader", password=PW, autocommit=True, connect_timeout=5)


def tables(dbname: str) -> list[str]:
    import psycopg

    with psycopg.connect(dbname=dbname) as conn:
        return [r[0] for r in conn.execute(
            "select tablename from pg_tables where schemaname = 'public' order by 1").fetchall()]


def test_not_created_outside_local(psql, reader_db):
    import psycopg

    with psycopg.connect(autocommit=True) as admin:
        if _role_exists(admin, "a5_reader"):
            pytest.skip("a5_reader が試験の前からある（ほかの試験か手元の DB）。作らないことは確かめられない")
    done = run_sql(psql, reader_db, "production")
    assert done.returncode == 0, done.stderr
    with psycopg.connect(autocommit=True) as admin:
        assert not _role_exists(admin, "a5_reader")


def test_created_on_local_and_can_run_twice(psql, reader_db):
    for _ in range(2):
        done = run_sql(psql, reader_db, "local")
        assert done.returncode == 0, done.stderr


def test_password_is_required(psql, reader_db):
    done = psql(reader_db, SQL.read_text(encoding="utf-8"), {"APP_ENV": "local", "DB_A5_READER_PASSWORD": ""})
    assert done.returncode != 0


def test_reads_every_table_but_session(psql, reader_db):
    assert run_sql(psql, reader_db, "local").returncode == 0
    import psycopg

    with connect_as_reader(reader_db) as conn:
        for t in tables(reader_db):
            if t in HIDDEN:
                with pytest.raises(psycopg.errors.InsufficientPrivilege):
                    conn.execute(f'select * from "{t}" limit 1')
            else:
                conn.execute(f'select * from "{t}" limit 1')


@pytest.mark.parametrize("sql", [
    "insert into sales_office (office_code) values ('X999')",
    "update sales_office set office_name = 'x'",
    "delete from sales_office",
    "truncate sales_office",
    "create table a5_reader_probe (id int)",
])
def test_cannot_write(psql, reader_db, sql):
    assert run_sql(psql, reader_db, "local").returncode == 0
    import psycopg

    with connect_as_reader(reader_db) as conn:
        with pytest.raises((psycopg.errors.InsufficientPrivilege, psycopg.errors.ReadOnlySqlTransaction)):
            conn.execute(sql)


def test_is_not_an_app_user(psql, reader_db):
    assert run_sql(psql, reader_db, "local").returncode == 0
    import psycopg

    with psycopg.connect(dbname=reader_db) as conn:
        assert conn.execute("select count(*) from app_user where login_id like 'a5%'").fetchone()[0] == 0


def test_init_runs_it_after_the_grants():
    init = (ROOT / "docker/db/10-init.sh").read_text(encoding="utf-8")
    assert "30-a5-reader.sql" in init
    assert init.index("20-grants.sql") < init.index("30-a5-reader.sql")


def test_env_example_has_a_local_only_password():
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "DB_A5_READER_PASSWORD=" in text


def test_compose_passes_the_password_and_env_to_db():
    compose = (ROOT / "compose.yaml").read_text(encoding="utf-8")
    db = compose[compose.index("\n  db:"):compose.index("\n  api:")]
    assert "DB_A5_READER_PASSWORD" in db and "APP_ENV" in db

