"""API の共通の決まり（specs/unit/sales/api_common.yaml）の単体テストの fixture。DB と組み立ては tests/unit/access/ の補助を使い回す（編集しない）。"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

ACCESS = pathlib.Path(__file__).resolve().parents[1] / "access"
sys.path.insert(0, str(ACCESS))

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_api_common", ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)

access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env
