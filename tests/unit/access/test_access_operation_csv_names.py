"""FN-043 操作記録の CSV の対象データを、エンティティの名前で出す（API-094。UT-1713。DC-249）。"""
from __future__ import annotations

import csv
import io

import yaml

from audit_support import OCTOBER, URL, auditor
from support import ROOT, assert_ok


def _entities() -> dict[str, str]:
    """テーブルの物理名 → エンティティの名前。名前の正はエンティティの定義。"""
    files = sorted((ROOT / "specs/design/sales/entities").glob("EN-*.yaml"))
    found = [yaml.safe_load(path.read_text(encoding="utf-8")) for path in files]
    return {entity["table"]: entity["name"] for entity in found}


def test_UT_1713_CSVの対象データはエンティティの名前で出す(env, db):
    api = auditor(env)
    names = _entities()
    assert len(names) > 40 and names["order_header"] == "受注ヘッダ"
    expected = {**names, "old_table": "old_table", None: ""}     # 定義に無い値は記録のまま。空は空
    for i, table in enumerate(expected):
        db.insert("operation_log", user_id="BATCH", operated_at=f"2027-10-02T10:{i:02}:00+09:00", operation_type="変更",
                  function_id="FN-001", result="成功", target_table=table, target_key=f"K{i:02}")
    response = api.get(URL, params={**OCTOBER, "format": "csv"})
    assert response.status_code == 200, response.text
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"), newline="")))
    assert {r["対象キー"]: r["対象データ"] for r in rows} == {f"K{i:02}": name for i, name in enumerate(expected.values())}

    # JSON の応答は今のまま（名前に替えるのは画面）
    items = assert_ok(api.get(URL, params={**OCTOBER, "size": 100}))["items"]
    assert {r["target_key"]: r.get("target_table") for r in items} == {f"K{i:02}": table for i, table in enumerate(expected)}
