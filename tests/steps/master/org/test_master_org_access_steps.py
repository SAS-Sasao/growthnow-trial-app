"""specs/features/sales/access.feature の @api のうち、前の周が結び付けず、マスタの API だけで確かめられる分。"""
from __future__ import annotations

import datetime as dt

from pytest_bdd import given, scenario, then, when

import support
from support import assert_ok

FEATURE = "sales/access.feature"
CONTRACT_PRICES = "/api/internal/contract-prices"
A, D = "H000000101", "H000000104"


@scenario(FEATURE, "役割が複数でも、その操作を呼べない役割の見える範囲は加えない")
def test_呼べない役割の範囲は加えない():
    pass


@given("営業と物流の役割を持つ「社員 S3」の担当の医療機関は「病院 A」だけで、「病院 D」にも契約単価がある")
def s3_with_contract_prices(env, db, ctx):
    ctx.s3 = env.add_user("user-s3", ["SALES", "LOGISTICS"], user_id="user-s3")
    support.add_institution(db, A, "病院 A", sales_rep_no=ctx.s3.employee_no)
    support.add_institution(db, D, "病院 D")
    db.insert("device_category", class_code="2", class_name="管理医療機器", class_rank=2,
              license_check_required=False)
    db.insert("product", product_code="Y000000001", product_name="管理品 Y", class_code="2", sales_unit="箱",
              base_unit="個", units_per_sales_unit=10, lot_managed=False, serial_managed=False,
              expiry_managed=False, tax_code="10", sales_status="販売中")
    for institution in (A, D):
        db.insert("contract_price", institution_code=institution, product_code="Y000000001",
                  valid_from=dt.date(2027, 4, 1), valid_to=dt.date(9999, 12, 31), contract_price="100.00",
                  approval_status="承認", entered_by="BATCH", approved_by="BATCH")


@given("「社員 S3」がログインしている")
def s3_logged_in(env, ctx):
    ctx.api = env.login(ctx.s3)


@when("「社員 S3」が契約単価を探す")
def search_contract_prices(ctx):
    ctx.response = ctx.api.get(CONTRACT_PRICES)


@then("「病院 A」の契約単価だけが出る")
def only_a(ctx):
    body = assert_ok(ctx.response)
    assert [item["institution_code"] for item in body["items"]] == [A]
    assert body["total"] == 1
