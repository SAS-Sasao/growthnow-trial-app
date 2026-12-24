"""price の組の細部: ロットなしの行(FN-034・EN-021)と一覧の今日の標準単価。DB の補助は単体テストのものを使う。"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

UNIT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(UNIT / "access"))
sys.path.insert(0, str(UNIT / "master" / "price"))

from master_price_support import P1, PRODUCTS, PriceWorld  # noqa: E402
from support import assert_ok  # noqa: E402

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_price_internal",
                                               UNIT / "access" / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)
access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env

LOTLESS = "product_code = %s AND lot_type = 'ロットなし'"


@pytest.fixture
def price(env):
    world = PriceWorld(env)
    yield world
    world.close()


@pytest.mark.parametrize("lot_managed, rows", [(False, 1), (True, 0)])
def test_登録でロットを管理しない商品だけにロットなしの行を作る(price, lot_managed, rows):
    assert_ok(price.register_product(P1, lot_managed=lot_managed), 201)
    assert price.db.count("lot", LOTLESS, [P1]) == rows
    assert price.db.count("lot_history", LOTLESS, [P1]) == rows


def test_ロットの管理をやめる変更で行を1つだけ作る(price):
    price.product()
    assert_ok(price.change_product(P1, 1, lot_managed=False))
    assert_ok(price.change_product(P1, 2, product_name="架空の別の名前"))
    assert price.db.count("lot", LOTLESS, [P1]) == 1


def test_一覧は今日に当たる標準単価を出す(price):
    price.product()
    price.standard("2027-04-01", "1100.00", "2027-09-30")
    price.standard("2027-10-01", "1234.50")
    body = assert_ok(price.api("商品部").get(PRODUCTS, params={"class_code": "02,03"}))
    assert [(i["product_code"], i["standard_price"]) for i in body["items"]] == [(P1, 1234.5)]
