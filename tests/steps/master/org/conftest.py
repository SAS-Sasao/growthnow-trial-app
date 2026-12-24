"""sales/master の org の組の @api のステップ定義の fixture。

DB・組み立て・呼び出し口の補助は tests/unit/access/ と tests/unit/master/org/ を使い回す（編集しない）。
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys
import types

import pytest

TESTS = pathlib.Path(__file__).resolve().parents[3]
ACCESS = TESTS / "unit" / "access"
sys.path.insert(0, str(ACCESS))
sys.path.insert(0, str(TESTS / "unit" / "master" / "org"))

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_master_org_steps",
                                               ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)

access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env


@pytest.fixture
def ctx():
    """1 件のシナリオで持ち回る値。"""
    return types.SimpleNamespace(response=None, result=None, people={})
