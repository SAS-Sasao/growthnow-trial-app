"""price: 商品の登録（API-054）は標準単価を作らず、標準単価は API-056 で登録する（FN-034。DC-199）。

仕様: specs/unit/sales/FN-034.yaml（UT-715・716・950・1563）。
"""
from __future__ import annotations

from master_price_support import P1, money
from support import assert_error, assert_ok

LOG_MESSAGE = "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください"
LOTLESS = "lot_type = 'ロットなし'"


def test_UT_715_ロットなしの行を作れないと商品の登録を戻す(price):
    code = "P0000000000000000103"
    price.api("商品部")
    price.db.fail_commit_on("lot")  # ロットなしの行を足した取引が DB の誤りで終わる
    response = price.register_product(code, lot_managed=False)
    assert response.status_code >= 500, response.text
    assert price.db.count("product") == 0
    assert price.db.count("lot") == 0
    assert price.db.count("standard_price") == 0


def test_UT_716_商品の登録はロットなしの行を作り標準単価は作らない(price):
    code = "P0000000000000000104"
    price.api("商品部")
    before = len(price.writes())
    assert_ok(price.register_product(code, lot_managed=False), 201)
    assert price.db.count("product", "product_code = %s", [code]) == 1
    assert price.db.count("lot", f"product_code = %s AND {LOTLESS}", [code]) == 1
    assert price.db.count("standard_price") == 0
    assert len(price.writes()) - before == 1


def test_UT_950_操作記録を書けなければ商品の登録を戻す(price):
    code = "P0000000000000000106"
    price.api("商品部")
    price.db.break_operation_log()
    response = price.register_product(code, class_code="03", lot_managed=False)
    assert_error(response, 500, "OPERATION_LOG_FAILED", LOG_MESSAGE)
    assert price.db.count("product") == 0
    assert price.db.count("lot") == 0
    assert price.db.count("standard_price") == 0


def test_UT_1563_標準単価の行を作れないと標準単価の登録を戻す(price):
    price.product()
    price.standard("2026-04-01", "1500.00")
    price.api("商品部")
    before = len(price.writes())
    price.db.fail_commit_on("standard_price")  # 標準単価の行を足した取引が DB の誤りで終わる
    response = price.add_standard("2027-10-01", 1600)
    assert response.status_code >= 500, response.text
    assert price.standards() == {"2026-04-01": ("9999-12-31", money("1500.00"))}
    assert len(price.writes()) == before
