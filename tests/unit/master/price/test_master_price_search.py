"""price: 契約単価の検索の件数の上限と見られる範囲（FN-036・FN-042）。"""
from __future__ import annotations

from master_price_support import H1, H2, P1, P2
from support import assert_error, assert_ok

FROM = "2027-10-01"
H3 = "H000000003"
P3 = "P0000000000000000003"


def keys(body):
    return sorted((i["institution_code"], i["product_code"]) for i in body["items"])


def test_UT_1327_契約単価の検索が1000件を超えると返さない(price):
    clerk = price.person("営業事務")
    price.db.execute(
        "INSERT INTO product (product_code, product_name, class_code, sales_unit, base_unit, "
        "units_per_sales_unit, lot_managed, serial_managed, expiry_managed, tax_code, sales_status, "
        "created_by, created_program, updated_by, updated_program) "
        "SELECT 'Q' || lpad(n::text, 19, '0'), '架空商品' || n, '02', '箱', '個', 10, true, false, false, "
        "'T010', '販売中', 'BATCH', 'TEST', 'BATCH', 'TEST' FROM generate_series(1, 1001) AS n")
    price.db.execute(
        "INSERT INTO contract_price (institution_code, product_code, valid_from, valid_to, contract_price, "
        "approval_status, entered_by, created_by, created_program, updated_by, updated_program) "
        "SELECT %s, product_code, DATE '2027-10-01', DATE '9999-12-31', 100.00, '入力', %s, "
        "'BATCH', 'TEST', 'BATCH', 'TEST' FROM product", [H1, clerk.user_id])
    response = price.search_contracts(institution_code=H1)
    assert_error(response, 422, "RESULT_LIMIT_OVER",
                 "条件に合う契約単価が 1,000 件を超えました。条件を絞ってください")
    assert "items" not in response.json()


def test_UT_1460_営業所長は自分の営業所の分だけを見る(price):
    for code in (P1, P2, P3):
        price.product(code)
    price.institution(H3, office="S02")
    for institution in (H1, H2):
        price.contract(FROM, institution=institution, product=P1)
    for code in (P1, P2, P3):
        price.contract(FROM, institution=H3, product=code)
    body = assert_ok(price.search_contracts(who="所長"))
    assert keys(body) == [(H1, P1), (H2, P1)]
    assert body["total"] == 2


def test_UT_1526_呼べない役割の範囲は足さない(price):
    price.product()
    user = price.person("営業と物流")
    price.db.execute("UPDATE medical_institution SET sales_rep_no = %s WHERE institution_code = %s",
                     [user.employee_no, H1])
    price.contract(FROM, institution=H1)
    price.contract(FROM, institution=H2)
    body = assert_ok(price.search_contracts(who="営業と物流"))
    assert keys(body) == [(H1, P1)]
