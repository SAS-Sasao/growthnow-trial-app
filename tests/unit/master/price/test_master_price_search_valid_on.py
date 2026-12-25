"""price: 契約単価の検索の判定日（FN-037。API-057）。仕様: specs/unit/sales/FN-037.yaml（UT-740・1564。DC-199）。"""
from __future__ import annotations

from master_price_support import H1
from support import assert_ok


def _three(price):
    price.product()
    price.contract("2027-04-01", "1000.00", "2027-09-30", status="承認")
    price.contract("2027-10-01", "1100.00", status="承認")
    price.contract("2027-12-01", "1200.00", status="入力")


def _found(body):
    return sorted((i["valid_from"], i["approval_status"]) for i in body["items"])


def test_UT_740_判定日を付けるとその日に当たる契約単価だけを返す(price):
    _three(price)
    body = assert_ok(price.search_contracts(institution_code=H1, valid_on="2027-10-15"))
    assert _found(body) == [("2027-10-01", "承認")]


def test_UT_1564_判定日を付けないと同じ組の契約単価を全部返す(price):
    _three(price)
    body = assert_ok(price.search_contracts(institution_code=H1))
    assert _found(body) == [("2027-04-01", "承認"), ("2027-10-01", "承認"), ("2027-12-01", "入力")]
