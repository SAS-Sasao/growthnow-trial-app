"""price: 標準単価（FN-034）。"""
from __future__ import annotations

from master_price_support import P1, money
from support import assert_error, assert_ok

OVERLAP = "同じ期間に始まる単価がもうあります"
LOG_MESSAGE = "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください"


def test_UT_708_同じ適用開始日の標準単価は足せない(price):
    price.product()
    price.standard("2027-04-01", "1100.00")
    response = price.add_standard("2027-04-01", 1200.0)
    assert_error(response, 422, "PRICE_PERIOD_OVERLAP", OVERLAP)
    assert price.db.count("standard_price") == 1


def test_UT_709_後に始まる版がある日には足せない(price):
    price.product()
    price.standard("2026-04-01", "1000.00", "2027-09-30")
    price.standard("2027-10-01", "1100.00")
    before = price.ends("standard_price")
    response = price.add_standard("2027-04-01", 1250.0)
    assert_error(response, 422, "PRICE_PERIOD_OVERLAP")
    assert price.db.count("standard_price") == 2
    assert price.ends("standard_price") == before


def test_UT_712_負の標準単価は登録しない(price):
    price.product()
    assert_error(price.add_standard("2027-10-01", -0.01), 400, "VALIDATION_ERROR")
    assert price.db.count("standard_price") == 0


def test_UT_713_標準単価0は登録しない(price):
    price.product()
    assert_error(price.add_standard("2027-10-01", 0.0), 400, "VALIDATION_ERROR")
    assert price.db.count("standard_price") == 0


def test_UT_714_小数3桁の標準単価は登録しない(price):
    price.product()
    assert_error(price.add_standard("2027-10-01", 123.456), 400, "VALIDATION_ERROR")
    assert price.db.count("standard_price") == 0


def test_UT_952_操作記録を書けなければ標準単価の追加を戻す(price):
    price.product(version=2)
    price.standard("2026-04-01", "1500.00")
    price.api("商品部")
    price.db.break_operation_log()
    response = price.add_standard("2027-10-01", 1600)
    assert_error(response, 500, "OPERATION_LOG_FAILED", LOG_MESSAGE)
    assert price.standards() == {"2026-04-01": ("9999-12-31", money("1500.00"))}
    assert price.product_row()["version"] == 2


def test_UT_1085_古い行の適用終了日の前後の値を操作内容に残す(price):
    price.product()
    price.standard("2027-04-01", "1500.00")
    assert_ok(price.add_standard("2027-10-01", 1600.0), 201)
    assert price.standards() == {"2027-04-01": ("2027-09-30", money("1500.00")),
                                 "2027-10-01": ("9999-12-31", money("1600.00"))}
    details = [r["operation_detail"] or "" for r in price.writes()]
    assert any("適用終了日" in t and "9999-12-31" in t and "2027-09-30" in t for t in details), details


def test_UT_1425_適用終了日を空で足すと前の版が閉じ終了日は空で返る(price):
    price.product()
    price.standard("2026-04-01", "1200.00")
    body = assert_ok(price.add_standard("2027-10-01", 1300.0), 201)
    assert body.get("valid_to") in (None, "")
    assert price.ends("standard_price") == {"2026-04-01": "2027-09-30", "2027-10-01": "9999-12-31"}
    assert price.view_standard("2027-10-01").get("valid_to") in (None, "")


def test_UT_1426_標準単価は001円を登録し000円は登録しない(price):
    price.product()
    assert_error(price.add_standard("2027-10-01", 0.00), 400, "VALIDATION_ERROR")
    assert price.db.count("standard_price") == 0
    assert_ok(price.add_standard("2027-10-01", 0.01), 201)
    assert price.standards()["2027-10-01"][1] == money("0.01")


def test_UT_1461_終わった版の適用終了日は変えない(price):
    price.product()
    price.standard("2026-04-01", "1000.00", "2026-09-30")
    price.standard("2027-04-01", "1100.00")
    assert_ok(price.add_standard("2027-10-01", 1300.0), 201)
    assert price.ends("standard_price") == {
        "2026-04-01": "2026-09-30", "2027-04-01": "2027-09-30", "2027-10-01": "9999-12-31"}


def test_UT_1462_新しい開始日にかかる版だけを閉じる(price):
    price.product()
    price.standard("2025-04-01", "900.00", "2026-03-31")
    price.standard("2026-04-01", "1000.00", "2027-03-31")
    price.standard("2027-04-01", "1100.00")
    assert_ok(price.add_standard("2027-10-01", 1300.0), 201)
    assert price.ends("standard_price") == {
        "2025-04-01": "2026-03-31", "2026-04-01": "2027-03-31",
        "2027-04-01": "2027-09-30", "2027-10-01": "9999-12-31"}


def test_UT_1463_商品の行を5秒待って取れなければ足さない(price):
    price.product()
    price.standard("2027-04-01", "1100.00")
    price.api("商品部")
    price.lock_product(P1)
    response = price.add_standard("2027-10-01", 1300.0)
    assert_error(response, 503, "LOCK_TIMEOUT", "混み合っています。もう一度操作してください")
    assert price.ends("standard_price") == {"2027-04-01": "9999-12-31"}
