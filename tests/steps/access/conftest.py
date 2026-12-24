"""sales/access の @api のステップ定義の fixture。

DB・組み立て・呼び出し口・時計の補助は tests/unit/access/ の support.py と conftest.py を使い回す（編集しない）。
登場人物は、アプリを組み立てる前にまとめて作る（手元の利用者の一覧は起動のときに読むため）。
状態の違い（停止・退職・メールアドレス無し）は、場面の「前提」で DB の行を直して作る。
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

UNIT = pathlib.Path(__file__).resolve().parents[2] / "unit" / "access"
sys.path.insert(0, str(UNIT))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import step_support  # noqa: E402

_spec = importlib.util.spec_from_file_location("access_unit_fixtures", UNIT / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)

access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env

@pytest.fixture
def world(env):
    env.clock.set(step_support.NOW)
    return step_support.World(env)
