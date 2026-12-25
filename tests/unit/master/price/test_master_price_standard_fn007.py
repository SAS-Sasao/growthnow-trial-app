"""price: 標準単価を足す（FN-007・FN-034 の UT-096・097・1055。MaintainProduct.add_standard_price・API-056）。

仕様の商品コード PRD-0000000000000001 は、この試験の架空の商品 P1（P0000000000000000001。商品コードは 20 桁）で置く。
"""
from __future__ import annotations

from master_price_support import money
from support import assert_error, assert_ok

OVERLAP = "同じ期間に始まる単価がもうあります"


def test_UT_096_同じ適用開始日の標準単価があると足せない(price):
    price.product()
    price.standard("2026-04-01", "1500.00")
    response = price.add_standard("2026-04-01", 1600)
    assert_error(response, 422, "PRICE_PERIOD_OVERLAP", OVERLAP)
    assert price.standards() == {"2026-04-01": ("9999-12-31", money("1500.00"))}


def test_UT_097_新しい開始日以後に始まる版があると足せない(price):
    price.product()
    price.standard("2027-10-01", "1600.00")
    before = price.standards()
    response = price.add_standard("2027-04-01", 1550)
    assert_error(response, 422, "PRICE_PERIOD_OVERLAP", OVERLAP)
    assert price.standards() == before
    assert price.db.count("standard_price") == 1


def test_UT_1055_今の版を前日で閉じ終わった版は変えずに新しい版を足す(price):
    price.product()
    price.standard("2025-04-01", "1400.00", "2026-03-31")
    price.standard("2026-04-01", "1500.00")
    assert_ok(price.add_standard("2027-10-01", 1600), 201)
    assert price.standards() == {
        "2025-04-01": ("2026-03-31", money("1400.00")),
        "2026-04-01": ("2027-09-30", money("1500.00")),
        "2027-10-01": ("9999-12-31", money("1600.00")),
    }


def test_UT_1046_いまの版を前日で閉じて新しい版を終わりなしで足す(price):
    price.product()
    price.standard("2026-04-01", "1500.00")
    body = assert_ok(price.add_standard("2027-10-01", 1600), 201)
    assert price.standards() == {"2026-04-01": ("2027-09-30", money("1500.00")),
                                 "2027-10-01": ("9999-12-31", money("1600.00"))}
    assert body.get("valid_to") in (None, "")
