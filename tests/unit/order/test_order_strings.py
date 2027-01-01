"""受注の API の必須の文字の欄は空を断る(UT-1710。DC-240・DC-244)。理由の欄は空白だけを断る(UT-1711。DC-244)。

受注の口はまだ実装していないので、今は赤になる。strict の xfail にしてあるので、実装して通るようになると不合格になる。
その時に xfail の行を外す。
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


not_built = pytest.mark.xfail(strict=True, raises=AssertionError, reason="受注の機能は未実装")


ORDERS = "/api/internal/orders"
PRICE_CHECK = "/api/internal/order-price-checks"
CORRECT = "/api/internal/order-requests/R00000000001/correct"
HEAD = {"institution_code": "H000000001", "destination_code": "D000000001"}
LINE = {"product_code": "PRD-0000000000000001", "quantity": 1}
BODIES = {
    "API-001": ("POST", ORDERS, {**HEAD, "channel": "電話", "order_type": "通常", "lines": [LINE]}),
    "API-005": ("PUT", f"{ORDERS}/J00000000001", {"version": 1, "destination_code": "D000000001", "lines": [LINE]}),
    "API-009": ("POST", PRICE_CHECK, {"institution_code": "H000000001", "order_type": "通常", "lines": [LINE]}),
    "API-010": ("POST", "/api/portal/orders", {"destination_code": "D000000001", "lines": [LINE]}),
    "API-013": ("PUT", "/api/portal/orders/J00000000001",
                {"version": 1, "destination_code": "D000000001", "lines": [LINE]}),
    "API-019": ("POST", CORRECT, {"version": 1, "institution_code": "H000000001",
                                  "lines": [{**LINE, "destination_code": "D000000001"}]}),
}
FIELDS = [("API-001", "institution_code"), ("API-001", "destination_code"), ("API-001", "product_code"),
          ("API-005", "destination_code"), ("API-005", "product_code"), ("API-009", "institution_code"),
          ("API-009", "product_code"), ("API-010", "destination_code"), ("API-010", "product_code"),
          ("API-013", "destination_code"), ("API-013", "product_code"), ("API-019", "institution_code"),
          ("API-019", "destination_code"), ("API-019", "product_code")]


def _empty(body, field):
    if field in body:
        return {**body, field: ""}
    return {**body, "lines": [{**line, field: ""} for line in body["lines"]]}


@not_built
@pytest.mark.parametrize("api, field", FIELDS, ids=[f"{api}-{field}" for api, field in FIELDS])
def test_UT_1710_受注の必須の文字の欄を空にして送ると断る(env, api, field):
    method, path, body = BODIES[api]
    role = "HOSPITAL_ORDER" if path.startswith("/api/portal") else "SALES_ADMIN"
    caller = env.login(env.add_user("user01", roles=(role,)))

    response = caller.request(method, path, json=_empty(body, field))

    assert_error(response, 400, "VALIDATION_ERROR")
    assert env.db.count("order_header") == 0


@not_built
def test_UT_1711_取込エラーの注文の取り消しの理由が空白だけなら断る(env):
    clerk = env.login(env.add_user("jimu01", roles=("SALES_ADMIN",)))

    response = clerk.request("POST", "/api/internal/order-requests/R00000000001/cancel",
                             json={"version": 1, "reason": " 　 "})

    assert_error(response, 400, "VALIDATION_ERROR")
