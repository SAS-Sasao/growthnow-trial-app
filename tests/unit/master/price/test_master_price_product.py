"""price: 商品のマスタ（FN-034・FN-035）。"""
from __future__ import annotations

from master_price_support import P1, P2, PRODUCTS
from support import assert_error, assert_ok

LOG_MESSAGE = "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください"
NEW = "P0000000000000000100"


def test_UT_702_同じ商品コードの商品は登録しない(price):
    price.product()
    response = price.register_product(P1)
    assert_error(response, 409, "DUPLICATE_KEY")
    assert price.db.count("product") == 1


def test_UT_703_高度管理医療機器はGS1番号が無いと登録しない(price):
    response = price.register_product(NEW, class_code="04")
    assert_error(response, 422, "GTIN_REQUIRED", "高度管理医療機器は GS1 バーコード番号が要ります")
    assert price.db.count("product") == 0


def test_UT_704_無い税区分の商品は登録しない(price):
    response = price.register_product("P0000000000000000101", tax_code="T999")
    assert_error(response, 422, "MASTER_NOT_FOUND")
    assert price.db.count("product") == 0


def test_UT_705_GS1番号の無い商品は高度管理医療機器に変えられない(price):
    price.product(class_code="03", version=2)
    response = price.change_product(P1, 2, class_code="04")
    assert_error(response, 422, "GTIN_REQUIRED")
    row = price.product_row()
    assert (row["class_code"], row["version"]) == ("03", 2)


def test_UT_706_無い医療機器分類には変えられない(price):
    price.product(version=2)
    response = price.change_product(P1, 2, class_code="99")
    assert_error(response, 422, "MASTER_NOT_FOUND")
    assert price.product_row()["version"] == 2


def test_UT_707_古い版では商品を直せない(price):
    price.product(units=10, version=3)
    response = price.change_product(P1, 2, units_per_sales_unit=20)
    assert_error(response, 409, "VERSION_CONFLICT")
    row = price.product_row()
    assert (row["units_per_sales_unit"], row["version"]) == (10, 3)


def test_UT_710_入数0は登録しない(price):
    response = price.register_product("P0000000000000000102", units_per_sales_unit=0)
    assert_error(response, 400, "VALIDATION_ERROR")
    assert price.db.count("product") == 0


def test_UT_711_入数1は登録する(price):
    code = "P0000000000000000102"
    response = price.register_product(code, units_per_sales_unit=1, sales_unit="箱", base_unit="本")
    assert_ok(response, 201)
    row = price.product_row(code)
    assert (row["units_per_sales_unit"], row["sales_unit"], row["base_unit"]) == (1, "箱", "本")
    assert price.db.count("product") == 1


def test_UT_717_営業事務は商品を登録できない(price):
    response = price.register_product("P0000000000000000105", who="営業事務")
    assert_error(response, 403, "FORBIDDEN")
    assert price.db.count("product") == 0


def test_UT_718_販売単位の数量を最小単位に換算する(price):
    from growthnow_trial.domain.master import Product

    product = Product(product_code=P1, units_per_sales_unit=10)
    assert product.to_minimum_unit(3) == 30


def test_UT_719_医療機関の利用者は社内の商品変更を呼べない(price):
    price.product()
    before = price.product_row()
    response = price.api("消費の報告の担当者").put(
        f"{PRODUCTS}/{P1}", json={"version": 1, **price.product_body(product_name="架空の別名")})
    assert_error(response, 401, "UNAUTHENTICATED")
    assert price.product_row() == before
    assert price.db.logs(result="拒否") == []


def test_UT_951_操作記録を書けなければ商品の変更を戻す(price):
    price.product(units=10, version=2)
    price.api("商品部")
    price.db.break_operation_log()
    response = price.change_product(P1, 2, units_per_sales_unit=20)
    assert_error(response, 500, "OPERATION_LOG_FAILED", LOG_MESSAGE)
    row = price.product_row()
    assert (row["units_per_sales_unit"], row["version"]) == (10, 2)


def test_UT_1326_商品の検索が1000件を超えると返さない(price):
    price.db.execute(
        "INSERT INTO product (product_code, product_name, class_code, sales_unit, base_unit, "
        "units_per_sales_unit, lot_managed, serial_managed, expiry_managed, tax_code, sales_status, "
        "created_by, created_program, updated_by, updated_program) "
        "SELECT 'Q' || lpad(n::text, 19, '0'), '架空商品' || n, '02', '箱', '個', 10, true, false, false, "
        "'T010', '販売中', 'BATCH', 'TEST', 'BATCH', 'TEST' FROM generate_series(1, 1001) AS n")
    response = price.api("商品部").get(PRODUCTS, params={"keyword": "架空"})
    assert_error(response, 422, "RESULT_LIMIT_OVER",
                 "条件に合う商品が 1,000 件を超えました。条件を絞ってください")
    assert "items" not in response.json()


def test_UT_1427_ほかの商品と同じGS1番号には変えられない(price):
    price.product(P1, gtin="04900000000016", version=2)
    price.product(P2, gtin="04900000000023")
    response = price.change_product(P1, 2, gtin="04900000000023")
    assert_error(response, 409, "DUPLICATE_KEY")
    row = price.product_row()
    assert (row["gtin"], row["version"]) == ("04900000000016", 2)


def test_UT_1539_ロットなしの行がある商品を直しても行は増やさない(price):
    price.product(lot_managed=False)
    price.db.insert("lot", product_code=P1, lot_type="ロットなし", shipping_stopped=False)
    response = price.change_product(P1, 1, product_name="架空の新しい名前")
    assert_ok(response)
    assert price.product_row()["product_name"] == "架空の新しい名前"
    assert price.db.count("lot", "product_code = %s AND lot_type = 'ロットなし'", [P1]) == 1
    assert price.db.count("lot") == 1
