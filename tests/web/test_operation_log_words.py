"""操作記録照会（SC-23）の言葉と日時の範囲。ブラウザも DB も使わず、画面の .ts を Node で直に呼ぶ。

- 対象データは、エンティティの名前で出す（SC-23 の検索条件の補足）。名前の抜けがあると、表の物理名がそのまま画面に出る
- 操作日時の条件は日付と時刻で、分まで入れる（SC-23 の search の type: timestamp）
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
NAMES = ROOT / "src/web/internal/src/screens/logNames.ts"
FORMAT = ROOT / "src/web/shared/format.ts"


def node(path, expression):
    """path の .ts を m として読み、式の値を返す。"""
    script = f"const m = await import({json.dumps(path.as_uri())}); console.log(JSON.stringify({expression}));"
    done = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, timeout=30, check=False)
    assert done.returncode == 0, done.stderr.strip()[-400:]
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_対象データの名前は全部のエンティティにあり仕様の名前と同じ():
    entities = [yaml.safe_load(path.read_text(encoding="utf-8")) for path in (ROOT / "specs/design/sales/entities").glob("EN-*.yaml")]
    expected = {entity["table"]: entity["name"] for entity in entities}
    assert len(expected) > 40
    actual = node(NAMES, "m.TABLE_NAMES")
    assert {t: actual.get(t) for t in expected} == expected
    assert set(actual) <= set(expected), set(actual) - set(expected)


def test_日時の条件は日本時間で送り_までは入れた分の終わりまで含む():
    assert node(FORMAT, 'm.minuteStartJst("2026-12-26T00:00")') == "2026-12-26T00:00:00+09:00"
    assert node(FORMAT, 'm.minuteEndJst("2026-12-26T17:59")') == "2026-12-26T17:59:59.999999+09:00"


def test_今の日時は日本時間の分まで():
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", node(FORMAT, "m.nowJst()"))
    assert node(FORMAT, "(Date.now = () => Date.parse('2026-12-31T15:04:59Z'), m.nowJst())") == "2027-01-01T00:04"
