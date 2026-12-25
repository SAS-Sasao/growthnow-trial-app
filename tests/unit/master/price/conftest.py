"""price の組の単体テストの fixture。DB と組み立ては tests/unit/access/ の補助を使い回す（編集しない）。"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ACCESS = HERE.parents[1] / "access"
sys.path.insert(0, str(ACCESS))
sys.path.insert(0, str(HERE))

import master_price_support  # noqa: E402

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_price", ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)

access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env


@pytest.fixture
def price(env):
    world = master_price_support.PriceWorld(env)
    yield world
    world.close()
