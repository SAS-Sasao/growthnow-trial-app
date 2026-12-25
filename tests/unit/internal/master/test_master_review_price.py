"""レビューの指摘の反映(商品・契約単価)。前提の行は tests/unit/master/price の補助を使う。"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

ACCESS = pathlib.Path(__file__).resolve().parents[2] / "access"
PRICE = pathlib.Path(__file__).resolve().parents[2] / "master" / "price"
sys.path.insert(0, str(ACCESS))
sys.path.insert(0, str(PRICE))

import master_price_support as s  # noqa: E402

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_price_review", ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)
access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env


@pytest.fixture
def price(env):
    world = s.PriceWorld(env)
    yield world
    world.close()


def _fields(response):
    assert response.status_code == 400, (response.status_code, response.text)
    return [e["field"] for e in response.json()["errors"]]


@pytest.mark.parametrize("over, field", [
    ({"sales_status": "販売終了"}, "discontinued_on"),
    ({"gtin": "ABC"}, "gtin"),
    ({"gtin": "123456789012345"}, "gtin"),
    ({"product_name_kana": "かくう"}, "product_name_kana"),
    ({"product_name": "架空\n商品"}, "product_name"),
])
def test_商品の入力の確認(price, over, field):
    assert _fields(price.register_product(s.P1, **over)) == [field]
    assert price.db.count("product") == 0


def test_販売終了は終了日があれば通り変更でも終了日が要る(price):
    response = price.register_product(s.P1, sales_status="販売終了", discontinued_on="2027-04-01",
                                      product_name_kana="カクウショウヒン", gtin="4900000000016")
    assert response.status_code == 201, response.text
    assert _fields(price.change_product(s.P1, 1)) == ["discontinued_on"]


@pytest.mark.parametrize("code", ["P/1", "P?1", "P 1", "P_%"])
def test_商品コードは英数字とハイフンだけ(price, code):
    assert _fields(price.register_product(code)) == ["product_code"]


def test_並びは重ねられず複数選択は選べる値の数まで(price):
    api = price.api("商品部")
    assert _fields(api.get(s.PRODUCTS, params={"sort": "product_code,-product_code"})) == ["sort"]
    assert api.get(s.PRODUCTS, params={"class_code": "01,02,03,04"}).status_code == 200
    assert _fields(api.get(s.PRODUCTS, params={"class_code": "01,02,03,04,01"})) == ["class_code"]
    clerk = price.api("営業事務")
    assert clerk.get(s.CONTRACTS, params={"approval_status": "入力,承認,差し戻し"}).status_code == 200
    over = {"approval_status": "入力,入力,入力,入力"}
    assert _fields(clerk.get(s.CONTRACTS, params=over)) == ["approval_status"]
