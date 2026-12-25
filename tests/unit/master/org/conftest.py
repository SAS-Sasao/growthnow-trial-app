"""sales/master（初期データ・暦・発行元・期限の知らせ）の単体テストの fixture。

DB・組み立て・呼び出し口・時計は tests/unit/access/ の support.py と conftest.py を使い回す（編集しない）。
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

ACCESS = pathlib.Path(__file__).resolve().parents[2] / "access"
sys.path.insert(0, str(ACCESS))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_master_org", ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)

access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env
