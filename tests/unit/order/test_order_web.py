"""Web の注文の変更の明細の上限と、送らない項目・null(UT-1708・1709。DC-238・DC-239)。

Web の注文の変更の口(API-013)はまだ実装していないので、今は赤になる。strict の xfail にしてあるので、実装して通るように
なると不合格になる。その時に xfail の行を外す。前提の行は DB に直に入れる。
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import pathlib
import sys
from decimal import Decimal

import pytest

ACCESS = pathlib.Path(__file__).resolve().parents[1] / "access"
sys.path.insert(0, str(ACCESS))

from support import assert_error  # noqa: E402

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_order_change", ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)
access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env

PRODUCT = "PRD-0000000000000001"
INSTITUTION = "H000000001"
DESTINATION = "D000000001"
TODAY = dt.date(2027, 4, 5)
ORDER_NO = "J00000000003"
URL = f"/api/portal/orders/{ORDER_NO}"

not_built = pytest.mark.xfail(strict=True, raises=AssertionError, reason="受注の機能は未実装")


@pytest.fixture
def clerk(env):
    """営業事務の呼び出し口と、受注を受けられる医療機関・納品先・商品(許可の要らない分類)・標準単価・与信。"""
    db = env.db
    db.insert("device_category", class_code="01", class_name="医療機器でない", class_rank=0,
              license_check_required=False)
    db.insert("tax_type", tax_code="T010", valid_from=dt.date(2019, 10, 1), valid_to=dt.date(9999, 12, 31),
              tax_name="架空の課税", tax_rate=Decimal("10.0"))
    db.insert("product", product_code=PRODUCT, product_name="架空商品", class_code="01", gtin=None,
              sales_unit="箱", base_unit="個", units_per_sales_unit=10, lot_managed=True, serial_managed=False,
              expiry_managed=False, tax_code="T010", sales_status="販売中")
    db.insert("standard_price", product_code=PRODUCT, valid_from=dt.date(2019, 10, 1),
              valid_to=dt.date(9999, 12, 31), standard_price=Decimal("1000.00"))
    db.insert("distribution_center", center_code="C01", center_name="架空第一物流センター", saturday_open=False,
              center_status="稼働")
    db.insert("delivery_destination", destination_code=DESTINATION, institution_code=INSTITUTION,
              destination_name="架空納品先", address="架空県架空市2", center_code="C01", destination_status="利用中")
    db.insert("credit_limit", billing_code="B000000001", credit_limit=3000000, set_on=TODAY, set_by="BATCH")
    user = env.add_user("jimu01", roles=("SALES_ADMIN",))
    caller = env.login(user)
    caller.user_id = user.user_id
    return caller


@pytest.fixture
def hospital(env, clerk):
    """医療機関担当者の呼び出し口。医療機関・納品先・商品は clerk の前提と同じ。"""
    user = env.add_user("hosp01", roles=("HOSPITAL_ORDER",))
    caller = env.login(user)
    caller.user_id = user.user_id
    return caller


def _order(env, clerk, lines, cancelled=(), **header):
    """登録(保留)の Web の注文を入れる。"""
    row = {"order_no": ORDER_NO, "order_date": TODAY, "received_at": env.clock(), "channel": "Web",
           "order_type": "通常", "institution_code": INSTITUTION, "destination_code": DESTINATION,
           "is_urgent": False, "same_day_shipping": False, "received_by": clerk.user_id,
           "total_amount": 1000 * (lines - len(cancelled)), "credit_result": "超過", **header}
    env.db.insert("order_header", **row)
    for no in range(1, lines + 1):
        gone = no in cancelled
        env.db.insert("order_detail", order_no=ORDER_NO, line_no=no, product_code=PRODUCT, quantity=1,
                      unit_price=Decimal("1000.00"), price_type="標準単価", amount=1000, shipped_quantity=0,
                      returned_quantity=0, status="取り消し" if gone else "保留",
                      hold_reason=None if gone else "与信超過", cancel_reason="架空の理由" if gone else None)


def _change(hospital, lines, **fields):
    body = {"version": 1, "destination_code": DESTINATION, "lines": lines, **fields}
    return hospital.request("PUT", URL, json=body)


@not_built
def test_UT_1708_Webの変更も取り消しの行を数えて100行になれば断る(env, clerk, hospital):
    _order(env, hospital, lines=99, cancelled=(1,))

    response = _change(hospital, [{"product_code": PRODUCT, "quantity": 1}])

    assert_error(response, 400, "VALIDATION_ERROR")
    assert env.db.count("order_detail", "order_no = %s", [ORDER_NO]) == 99


@not_built
def test_UT_1709_Webの変更は送らない備考を変えず_nullの希望納品日は空にする(env, clerk, hospital):
    _order(env, hospital, lines=1, requested_date=dt.date(2027, 4, 8), remarks="午前着")

    response = _change(hospital, [{"line_no": 1, "product_code": PRODUCT, "quantity": 1}], requested_date=None)

    assert response.status_code == 200
    row = env.db.one("SELECT * FROM order_header WHERE order_no = %s", [ORDER_NO])
    assert row["requested_date"] is None
    assert row["remarks"] == "午前着"
