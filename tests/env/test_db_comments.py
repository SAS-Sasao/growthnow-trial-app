"""DB の全部の表と列にコメントがあり、エンティティ定義の論理名と合う（A5:SQL などがコメントを論理名として出すため）。

生成した db/schema.sql を一時の DB に流し、pg_catalog から読んで、エンティティ定義（specs/design/<業務>/entities）から
求めた論理名と比べる。列のコメントは「論理名」か「論理名。番号の採り方の注記」の形（tools/gen_ddl.py）。
"""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]

sys.path.insert(0, str(ROOT / "tools"))
import data_std  # noqa: E402
import gen_ddl  # noqa: E402


def expected() -> dict[str, tuple[str, dict[str, str]]]:
    """表の物理名 → (表の論理名, {列の物理名: 列の論理名})。"""
    std = data_std.load_standard()
    out: dict[str, tuple[str, dict[str, str]]] = {}
    for e in gen_ddl.load(ROOT):
        cols = {a["column"]: a["name"] for a in data_std.physical_attributes(e, std)}
        if e.get("tenant"):
            cols["tenant_id"] = "テナント ID"
        out[e["table"]] = (e["name"], cols)
        h = data_std.history_table(e, std)
        if h:
            hcols = {a["column"]: a["name"] for a in h["attributes"] + h["_common"]}
            if h.get("tenant"):
                hcols["tenant_id"] = "テナント ID"
            out[h["table"]] = (h["name"], hcols)
    return out


def actual(dbname: str) -> dict[str, tuple[str | None, dict[str, str | None]]]:
    import psycopg

    q_tables = """
      select c.relname, obj_description(c.oid, 'pg_class')
      from pg_class c join pg_namespace n on n.oid = c.relnamespace
      where n.nspname = 'public' and c.relkind in ('r', 'p') order by 1"""
    q_cols = """
      select c.relname, a.attname, col_description(c.oid, a.attnum)
      from pg_class c join pg_namespace n on n.oid = c.relnamespace
      join pg_attribute a on a.attrelid = c.oid and a.attnum > 0 and not a.attisdropped
      where n.nspname = 'public' and c.relkind in ('r', 'p') order by 1, a.attnum"""
    with psycopg.connect(dbname=dbname) as conn:
        out = {t: (cm, {}) for t, cm in conn.execute(q_tables).fetchall()}
        for t, col, cm in conn.execute(q_cols).fetchall():
            out[t][1][col] = cm
    return out


def logical(comment: str | None) -> str | None:
    """列のコメントから論理名を取る（「。」の後の番号の注記を外す）。"""
    return None if comment is None else comment.split("。", 1)[0]


def test_every_table_and_column_has_a_comment(schema_db):
    act = actual(schema_db)
    assert act, "public に表が無い"
    no_table = [t for t, (cm, _) in act.items() if not (cm or "").strip()]
    no_col = [f"{t}.{c}" for t, (_, cols) in act.items() for c, cm in cols.items() if not (cm or "").strip()]
    assert not no_table, f"コメントの無い表: {no_table}"
    assert not no_col, f"コメントの無い列: {no_col}"


def test_tables_match_entity_definitions(schema_db):
    exp, act = expected(), actual(schema_db)
    assert sorted(act) == sorted(exp), "DB の表とエンティティ定義の表が合わない（db/schema.sql を作り直す）"
    wrong = {t: (act[t][0], exp[t][0]) for t in exp if act[t][0] != exp[t][0]}
    assert not wrong, f"表の論理名が合わない（DB, 定義）: {wrong}"


def test_columns_match_entity_definitions(schema_db):
    exp, act = expected(), actual(schema_db)
    missing, wrong = [], {}
    for t, (_, cols) in exp.items():
        got = act.get(t, (None, {}))[1]
        if sorted(got) != sorted(cols):
            missing.append(t)
            continue
        for c, name in cols.items():
            if logical(got[c]) != name:
                wrong[f"{t}.{c}"] = (got[c], name)
    assert not missing, f"列の並びがエンティティ定義と合わない表: {missing}"
    assert not wrong, f"列の論理名が合わない（DB, 定義）: {wrong}"


@pytest.mark.parametrize("comment, name", [("ロット ID。シーケンス lot_lot_id_seq から取る", "ロット ID"), ("ログイン ID", "ログイン ID")])
def test_logical_name_drops_the_numbering_note(comment, name):
    assert logical(comment) == name
