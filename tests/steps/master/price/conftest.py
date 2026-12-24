"""master.feature の price の組のステップの fixture。単体テストの補助を使い回す。"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

TESTS = pathlib.Path(__file__).resolve().parents[3]
UNIT_PRICE = TESTS / "unit" / "master" / "price"
ACCESS = TESTS / "unit" / "access"
sys.path.insert(0, str(ACCESS))
sys.path.insert(0, str(UNIT_PRICE))

import master_price_support  # noqa: E402

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_price_steps", ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)

access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env


@pytest.fixture
def price(env):
    env.clock.set("2028-01-12T09:00:00+09:00")
    world = master_price_support.PriceWorld(env)
    yield world
    world.close()
