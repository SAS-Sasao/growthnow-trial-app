"""医療機関の担当者は社内向けの契約単価の検索（API-057）を呼べない。仕様: specs/unit/sales/FN-037.yaml（UT-739。DC-199）。

自分の医療機関の契約単価は Web 注文の商品の検索（API-015・UT-1562）で見る。UT-1562 は Web 注文の機能の分で、ここでは確かめない。
"""
from __future__ import annotations

from master_price_support import CONTRACTS, H1, H2, P1
from support import assert_error


def test_UT_739_医療機関の担当者は社内向けの契約単価の検索を呼べない(price):
    price.product()
    price.contract("2027-04-01", "1200.00", status="承認", institution=H1)
    price.contract("2027-04-01", "1100.00", status="承認", institution=H2)
    user = price.env.add_user("hosp01", ["HOSPITAL_ORDER"], user_id="hosp01", institution=H1)
    api = price.env.login(user)
    response = api.get(CONTRACTS, params={"product_code": P1})
    assert_error(response, 401, "UNAUTHENTICATED")
    assert "contract_price" not in response.text
    assert price.db.logs(result="拒否") == []
