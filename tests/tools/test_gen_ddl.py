import pathlib
import sys

import customer_words
import gen_ddl
import id_shapes
import program_scan

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools/stacks/python-react"))
import read_programs  # noqa: E402


def test_外部キーの先を先に作り_enum_は_CHECK_になる():
    ents = [
        {"id": "EN-002", "name": "受注", "table": "orders", "attributes": [
            {"name": "受注番号", "column": "order_no", "type": "string(20)", "pk": True},
            {"name": "医療機関", "column": "facility_code", "type": "string(10)", "required": True, "fk": "EN-001.facility_code"},
            {"name": "状態", "column": "status", "type": "enum(登録,確定)", "required": True}]},
        {"id": "EN-001", "name": "医療機関", "table": "facilities", "tenant": True, "attributes": [
            {"name": "医療機関コード", "column": "facility_code", "type": "string(10)", "pk": True}]},
    ]
    sql = gen_ddl.generate(ents)
    assert sql.index("CREATE TABLE facilities") < sql.index("CREATE TABLE orders")
    assert "CHECK (status IN ('登録', '確定'))" in sql
    assert "ENABLE ROW LEVEL SECURITY" in sql
    assert "PRIMARY KEY (tenant_id, facility_code)" in sql


def test_先頭の説明の_1_行目は_発注元が読む文で_道具の名前は_2_行目から下に残す():
    """プログラム一覧の本は、ソースの先頭の説明の 1 行目をそのまま載せる。"""
    sql = gen_ddl.generate([{"id": "EN-001", "name": "受注", "table": "orders", "attributes": [{"name": "番号", "column": "no", "type": "integer", "pk": True}]}])
    said = read_programs.head(sql, "sql")
    shown = program_scan.first_sentence(said)
    assert shown == "データベースの表・索引・制約の定義。テーブル定義から自動で作る"
    assert customer_words.program_words(shown) == []
    assert "YAML" not in shown and "tools/" not in shown
    assert any("手で直さない" in x and "tools/gen_ddl.py" in x for x in said[1:])
    assert id_shapes.opened(" ".join(said), program_scan.NAMED) == []          # 表の番号の行が先頭の説明に混じらない
