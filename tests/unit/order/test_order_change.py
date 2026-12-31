"""受注の変更の明細の上限(UT-1697・1698。DC-238)と、送らない項目・null(UT-1699〜1701。DC-239)。

受注の変更の口(API-005)はまだ実装していないので、今は赤になる。strict の xfail にしてあるので、実装して通るようになると
不合格になる。その時に xfail の行を外す。前提の行は DB に直に入れる(登録の口もまだ無いため)。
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

ORDER_NO = "J00000000002"
URL = f"/api/internal/orders/{ORDER_NO}"
PRODUCT = "PRD-0000000000000001"
INSTITUTION = "H000000001"
DESTINATION = "D000000001"
TODAY = dt.date(2027, 4, 5)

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


def _order(env, clerk, lines=1, cancelled=(), **header):
    """受注ヘッダと、確定の明細(cancelled の番号は取り消し)を lines 行入れる。"""
    row = {"order_no": ORDER_NO, "order_date": TODAY, "received_at": env.clock(), "channel": "電話",
           "order_type": "通常", "institution_code": INSTITUTION, "destination_code": DESTINATION,
           "is_urgent": False, "same_day_shipping": False, "received_by": clerk.user_id,
           "total_amount": 1000 * (lines - len(cancelled)), "credit_result": "限度内", **header}
    env.db.insert("order_header", **row)
    for no in range(1, lines + 1):
        gone = no in cancelled
        env.db.insert("order_detail", order_no=ORDER_NO, line_no=no, product_code=PRODUCT, quantity=1,
                      unit_price=Decimal("1000.00"), price_type="標準単価", amount=1000, shipped_quantity=0,
                      returned_quantity=0, status="取り消し" if gone else "確定",
                      cancel_reason="架空の理由" if gone else None)


def _change(clerk, lines=(), **fields):
    body = {"version": 1, "destination_code": DESTINATION,
            "lines": list(lines) or [{"line_no": 1, "product_code": PRODUCT, "quantity": 1}], **fields}
    return clerk.request("PUT", URL, json=body)


def _header(env):
    return env.db.one("SELECT * FROM order_header WHERE order_no = %s", [ORDER_NO])


NEW_LINE = {"product_code": PRODUCT, "quantity": 1}
FILLED = {"requested_date": dt.date(2027, 4, 8), "is_urgent": True, "remarks": "午前着"}


@not_built
def test_UT_1697_変更で足して99行になるのは受ける(env, clerk):
    _order(env, clerk, lines=98, cancelled=(1,))

    response = _change(clerk, lines=[NEW_LINE])

    assert response.status_code == 200
    assert env.db.count("order_detail", "order_no = %s", [ORDER_NO]) == 99
    assert env.db.scalar("SELECT max(line_no) FROM order_detail WHERE order_no = %s", [ORDER_NO]) == 99


@not_built
def test_UT_1698_取り消しの行も数えて100行になる変更は断る(env, clerk):
    _order(env, clerk, lines=99, cancelled=(1,))

    response = _change(clerk, lines=[NEW_LINE])

    assert_error(response, 400, "VALIDATION_ERROR")
    assert env.db.count("order_detail", "order_no = %s", [ORDER_NO]) == 99
    assert _header(env)["version"] == 1


@not_built
def test_UT_1699_送らない希望納品日と緊急受注と備考は変えない(env, clerk):
    _order(env, clerk, **FILLED)

    response = _change(clerk, lines=[{"line_no": 1, "product_code": PRODUCT, "quantity": 2}])

    assert response.status_code == 200
    header = _header(env)
    assert (header["requested_date"], header["is_urgent"], header["remarks"]) == (dt.date(2027, 4, 8), True, "午前着")
    assert env.db.scalar("SELECT quantity FROM order_detail WHERE order_no = %s AND line_no = 1", [ORDER_NO]) == 2


@not_built
def test_UT_1700_nullで送った希望納品日と備考は空になる(env, clerk):
    _order(env, clerk, **FILLED)

    response = _change(clerk, requested_date=None, remarks=None)

    assert response.status_code == 200
    header = _header(env)
    assert (header["requested_date"], header["is_urgent"], header["remarks"]) == (None, True, None)


@not_built
def test_UT_1701_緊急受注のnullは断る(env, clerk):
    _order(env, clerk, **FILLED)

    response = _change(clerk, is_urgent=None)

    assert_error(response, 400, "VALIDATION_ERROR")
    header = _header(env)
    assert (header["is_urgent"], header["version"]) == (True, 1)
