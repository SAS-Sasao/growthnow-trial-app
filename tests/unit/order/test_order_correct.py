"""取込エラーの注文の修正登録は、納品先ごとに受注を分ける(UT-1704〜1707。DC-242)。

修正登録の口(API-019)はまだ実装していないので、今は赤になる。strict の xfail にしてあるので、実装して通るようになると
不合格になる。その時に xfail の行を外す。前提の行は DB に直に入れる。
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
SECOND = "D000000002"
TODAY = dt.date(2027, 4, 5)
REQUEST_NO = "E00000000002"
URL = f"/api/internal/order-requests/{REQUEST_NO}/correct"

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


def _request(env):
    """取込エラーの注文 1 件と、その連携記録と、もう 1 つの納品先を入れる。"""
    db = env.db
    db.insert("delivery_destination", destination_code=SECOND, institution_code=INSTITUTION,
              destination_name="架空納品先2", address="架空県架空市3", center_code="C01", destination_status="利用中")
    db.insert("interface_log", interface_log_id=1, channel="EDI注文", direction="受け取り", file_name="架空.dat",
              content_hash="0" * 64, process_status="済")
    db.insert("order_request_header", request_no=REQUEST_NO, received_at=env.clock(), file_name="架空.dat",
              interface_log_id=1, reply_status="確認中返信済", partner_slip_no="S-1",
              received_institution_code="H-1", institution_code=INSTITUTION, import_status="取込エラー",
              error_reason="架空の理由")
    for no, destination in ((1, DESTINATION), (2, SECOND)):
        db.insert("order_request_detail", request_no=REQUEST_NO, line_no=no, received_product_code="4900000000011",
                  product_code=PRODUCT, received_destination_code=f"N-{no}", destination_code=destination,
                  quantity=1)


def _line(destination, quantity=1, **extra):
    return {"destination_code": destination, "product_code": PRODUCT, "quantity": quantity, **extra}


def _correct(clerk, *lines):
    return clerk.request("POST", URL, json={"version": 1, "institution_code": INSTITUTION, "lines": list(lines)})


def _status(env):
    return env.db.scalar("SELECT import_status FROM order_request_header WHERE request_no = %s", [REQUEST_NO])


@not_built
def test_UT_1704_納品先が2つの注文を直すと受注が納品先ごとに2件できる(env, clerk):
    _request(env)

    response = _correct(clerk, _line(DESTINATION), _line(SECOND))

    assert response.status_code == 201
    assert [order["destination_code"] for order in response.json()["orders"]] == [DESTINATION, SECOND]
    assert env.db.count("order_header", "request_no = %s", [REQUEST_NO]) == 2
    assert _status(env) == "修正済"


@not_built
def test_UT_1705_片方が与信の限度を超えても2件とも登録し超える受注は保留にする(env, clerk):
    _request(env)

    response = _correct(clerk, _line(DESTINATION), _line(SECOND, quantity=9999))

    assert response.status_code == 201
    assert [order["credit_result"] for order in response.json()["orders"]] == ["限度内", "超過"]
    assert env.db.count("order_detail", "status = %s", ["保留"]) == 1
    assert env.db.count("order_detail", "status = %s", ["確定"]) == 1


@not_built
def test_UT_1706_片方の納品先に誤りがあれば受注を1件も作らない(env, clerk):
    _request(env)

    response = _correct(clerk, _line(DESTINATION), _line("D999999999"))

    assert_error(response, 422, "MASTER_NOT_FOUND")
    assert env.db.count("order_header") == 0
    assert _status(env) == "取込エラー"


@not_built
def test_UT_1707_同じ納品先の明細の希望納品日が違えば断る(env, clerk):
    _request(env)

    response = _correct(clerk, _line(DESTINATION, requested_date="2027-04-08"),
                        _line(DESTINATION, requested_date="2027-04-09"))

    assert_error(response, 400, "VALIDATION_ERROR")
    assert env.db.count("order_header") == 0
    assert _status(env) == "取込エラー"
