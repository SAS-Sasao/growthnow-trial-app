"""MD-28 RequestBody.validate: 要求に無い項目を断る（UT-1661・1662。DC-218。specs/unit/sales/api_common.yaml）。

対象は、本文を受ける API のうち実装してある 33 本（入れ子は 4 本）。本文は形だけを合わせた物で、
応答の errors が足した項目の 1 件だけであることで「ほかは形が合っている」ことも同時に確かめる。
対象の行が無くてもよい（形の確認で断るので、業務の処理まで進まない）。
まだ作っていない API は、下の「本文を受ける全部の API の型」の試験が、作った時点で当たる。
"""
from __future__ import annotations

import copy

import pytest
import yaml

from support import ROOT, assert_error

ITEM = "unknown_item"
INVALID = "入力に誤りがあります。印の付いた欄を直してください"

I = "/api/internal"
INST = I + "/institutions"
H = INST + "/H000000001"
CONTRACT = I + "/contract-prices/H000000001/P001/2027-04-01"
USER = I + "/users/U-none"

_ADDRESS = {"postal_code": "000-0000", "address": "架空県架空市 1"}
_INSTITUTION = {"institution_name": "架空医院", "institution_name_kana": "カクウイイン", "institution_type": "病院",
                "billing_code": "B000000001", "office_code": "S01", "trade_status": "取引中"}
_DESTINATION = {"destination_name": "架空の納品先", "address": "架空県架空市 1", "center_code": "C01",
                "destination_status": "利用中"}
_BILLING = {"billing_name": "架空請求先", "billing_type": "医療機関ごと", **_ADDRESS}
_PRODUCT = {"product_name": "架空商品", "class_code": "02", "sales_unit": "箱", "base_unit": "個",
            "units_per_sales_unit": 10, "lot_managed": True, "serial_managed": False, "expiry_managed": True,
            "tax_code": "T010", "sales_status": "販売中"}
_CONTACT = {"institution_code": "H000000001", "contact_name": "架空 花子"}
_EMPLOYEE = {"employee_name": "架空 太郎", "office_code": "S01"}

# API の番号: (メソッド, 道, 呼ぶ利用者の役割（None はログインしない）, 形の合う本文)
CASES = {
    "API-040": ("POST", INST, "SALES_ADMIN", {"institution_code": "H000000009", **_INSTITUTION}),
    "API-041": ("PUT", H, "SALES_ADMIN", {"version": 1, **_INSTITUTION}),
    "API-042": ("POST", H + "/destinations", "SALES_ADMIN", {"destination_code": "D000000009", **_DESTINATION}),
    "API-043": ("PUT", I + "/destinations/D000000001", "SALES_ADMIN", {"version": 1, **_DESTINATION}),
    "API-044": ("POST", H + "/licenses", "QA_REGULATORY",
                {"license_type_code": "L001", "valid_from": "2027-04-01", "valid_to": "2033-03-31",
                 "license_no": "架空許可-1", "verified_on": "2027-04-01"}),
    "API-045": ("PUT", H + "/licenses/L001/2027-04-01", "QA_REGULATORY",
                {"version": 1, "valid_to": "2033-03-31", "license_no": "架空許可-1", "verified_on": "2027-04-01"}),
    "API-046": ("PUT", H + "/credit-limit", "ACCOUNTING", {"credit_limit": 1000}),
    "API-047": ("PUT", H + "/short-expiry-consent", "SALES_ADMIN",
                {"consent_status": "了承", "consented_on": "2027-04-01", "consenter_title": "薬剤部長"}),
    "API-050": ("POST", I + "/billing-parties", "ACCOUNTING", {"billing_code": "B000000009", **_BILLING}),
    "API-051": ("PUT", I + "/billing-parties/B000000001", "ACCOUNTING", {"version": 1, **_BILLING}),
    "API-054": ("POST", I + "/products", "PRODUCT", {"product_code": "P009", **_PRODUCT}),
    "API-055": ("PUT", I + "/products/P001", "PRODUCT", {"version": 1, **_PRODUCT}),
    "API-056": ("POST", I + "/products/P001/standard-prices", "PRODUCT",
                {"valid_from": "2027-04-01", "standard_price": "100.00"}),
    "API-058": ("POST", I + "/contract-prices", "SALES_ADMIN",
                {"institution_code": "H000000001", "product_code": "P001", "valid_from": "2027-04-01",
                 "contract_price": "90.00"}),
    "API-059": ("PUT", CONTRACT, "SALES_ADMIN", {"version": 1, "contract_price": "90.00"}),
    "API-060": ("POST", CONTRACT + "/approve", "BRANCH_MANAGER", {"version": 1}),
    "API-061": ("POST", CONTRACT + "/reject", "BRANCH_MANAGER", {"version": 1, "reject_reason": "架空の理由"}),
    "API-079": ("POST", I + "/auth/logout", "IT_ADMIN", {"reason": "操作"}),
    "API-083": ("POST", "/api/portal/auth/logout", "HOSPITAL_ORDER", {"reason": "操作"}),
    "API-088": ("POST", I + "/users", "IT_ADMIN",
                {"user_type": "社員", "login_id": "new01", "employee_no": "E000000001", "employee": _EMPLOYEE,
                 "role_codes": ["SALES_ADMIN"]}),
    "API-089": ("PUT", USER, "IT_ADMIN", {"version": 1, "login_id": "new02"}),
    "API-090": ("PUT", USER + "/roles", "IT_ADMIN", {"version": 1, "role_codes": ["SALES_ADMIN"]}),
    "API-091": ("POST", USER + "/suspend", "IT_ADMIN", {"version": 1, "suspended_on": "2027-10-01"}),
    "API-092": ("POST", USER + "/resume", "IT_ADMIN", {"version": 1}),
    "API-102": ("POST", "/api/auth/password-reset", None, {"login_id": "it01"}),
    "API-103": ("POST", "/api/auth/password-reset/confirm", None,
                {"token": "no-such-token", "new_password": "Kakuu-pass-0001"}),
    "API-104": ("POST", "/api/auth/password", "IT_ADMIN",
                {"current_password": "123456", "new_password": "Kakuu-pass-0001"}),
    "API-105": ("POST", USER + "/temporary-password", "IT_ADMIN", {"version": 1}),
    "API-106": ("POST", USER + "/unlock", "IT_ADMIN", {"version": 1}),
    "API-108": ("PUT", I + "/business-calendar", "IT_ADMIN",
                {"year": 2028, "days": [{"calendar_date": "2028-01-04", "is_business_day": False}]}),
    "API-109": ("PUT", I + "/center-operating-days", "LOGISTICS",
                {"center_code": "C01", "days": [{"calendar_date": "2028-01-04", "is_operating": False}]}),
    "API-111": ("PUT", I + "/invoice-issuer", "ACCOUNTING",
                {"issuer_name": "架空卸", **_ADDRESS, "phone_no": "00-0000-0000",
                 "registration_no": "T0000000000000", "bank_name": "架空銀行", "bank_branch_name": "架空支店",
                 "deposit_type": "普通", "account_no": "0000001", "account_holder": "カクウオロシ",
                 "payment_due_months": 1}),
    "API-113": ("POST", "/api/auth/local/login", None, {"login_id": "it01", "password": "123456"}),
}

# 入れ子を持つ API の、入れ子の 1 つ目: (API, 本文の中の場所, 足した後の本文)
NESTED = (
    ("API-088", "employee", CASES["API-088"][3]),
    ("API-088", "contact", {"user_type": "医療機関担当者", "login_id": "new01", "contact": _CONTACT,
                            "role_codes": ["HOSPITAL_ORDER"]}),
    ("API-089", "employee", {"version": 1, "employee": {"employee_name": "架空 次郎"}}),
    ("API-089", "contact", {"version": 1, "contact": {"contact_name": "架空 花子"}}),
    ("API-108", "days.0", {"days": [{"calendar_date": "2028-01-04", "is_business_day": False},
                                    {"calendar_date": "2028-01-05", "is_business_day": False}]}),
    ("API-109", "days.0", CASES["API-109"][3]),
)


def _snapshot(db) -> dict:
    """全部の表の行。session は要求のたびに期限が延びるので除く。"""
    tables = [r["tablename"] for r in db.all("SELECT tablename FROM pg_tables WHERE schemaname = 'public' "
                                             "AND tablename <> 'session' ORDER BY tablename")]
    return {t: sorted(str(r) for r in db.all(f'SELECT * FROM "{t}"')) for t in tables}


def _refused(env, api_id: str, body: dict, field: str) -> None:
    method, path, role, _ = CASES[api_id]
    if role is None:
        env.add_user("it01", ["IT_ADMIN"])
        caller = env.client()
    else:
        caller = env.login(env.add_user("caller01", [role]))
    before = _snapshot(env.db)
    response = caller.request(method, path, json=body)
    assert_error(response, 400, "VALIDATION_ERROR", INVALID)
    assert [e["field"] for e in response.json()["errors"]] == [field]
    assert _snapshot(env.db) == before


@pytest.mark.parametrize("api_id", CASES)
def test_UT_1661_本文の一番上の要求に無い項目を断る(env, api_id):
    _refused(env, api_id, {**CASES[api_id][3], ITEM: 1}, ITEM)


@pytest.mark.parametrize("api_id,where,body", NESTED, ids=[f"{a}-{w}" for a, w, _ in NESTED])
def test_UT_1662_入れ子の要求に無い項目を断る(env, api_id, where, body):
    body = copy.deepcopy(body)
    target = body
    for part in where.split("."):
        target = target[int(part)] if part.isdigit() else target[part]
    target[ITEM] = 1
    _refused(env, api_id, body, f"{where}.{ITEM}")


def _open_objects(schema: dict, components: dict, seen: frozenset = frozenset()) -> list[str]:
    """要求に無い項目を受ける object の名前（入れ子も）。"""
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[-1]
        return [] if name in seen else _open_objects(components[name], components, seen | {name})
    found = []
    if schema.get("type") == "object" and schema.get("additionalProperties") is not False:
        found.append(schema.get("title") or "?")
    children = [*schema.get("properties", {}).values(), *schema.get("anyOf", []), *schema.get("allOf", []),
                *schema.get("oneOf", [])]
    if "items" in schema:
        children.append(schema["items"])
    return found + [n for child in children for n in _open_objects(child, components, seen)]


def test_UT_1661_本文を受ける全部の道の型は要求に無い項目を受けない(env):
    """作ってある道の全部（後で作る API も当たる）。"""
    spec = env.app.openapi()
    components = spec.get("components", {}).get("schemas", {})
    bodies = {f"{method.upper()} {path}": op["requestBody"]["content"]["application/json"]["schema"]
              for path, ops in spec["paths"].items() for method, op in ops.items() if "requestBody" in op}
    assert len(bodies) >= len(CASES)
    open_ones = {name: found for name, schema in bodies.items() if (found := _open_objects(schema, components))}
    assert open_ones == {}


def test_UT_1661_APIの定義は本文に無い項目を許さない():
    spec = yaml.safe_load((ROOT / "specs/design/sales/openapi.yaml").read_text(encoding="utf-8"))
    components = spec["components"].get("schemas", {})
    bodies = {op["x-id"]: next(iter(op["requestBody"]["content"].values()))["schema"]  # API-072 は multipart
              for ops in spec["paths"].values() for op in ops.values()
              if isinstance(op, dict) and "requestBody" in op}
    assert len(bodies) == 64
    assert {api: found for api, schema in bodies.items() if (found := _open_objects(schema, components))} == {}
