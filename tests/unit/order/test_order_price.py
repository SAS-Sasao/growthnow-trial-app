"""守る原則 1「営業事務は単価を書き換えない」(UT-1696。DC-232)。営業事務が使える受注の書き込みの口は、単価を受け取らない。

受注の機能はまだ実装していないので、今は赤になる(口が無い)。strict の xfail にしてあるので、実装して通るようになると
不合格になる。その時に xfail の行を外す。DB など土台の誤りは AssertionError でないので、赤の数に入らない。
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

ACCESS = pathlib.Path(__file__).resolve().parents[1] / "access"
sys.path.insert(0, str(ACCESS))

from support import assert_error  # noqa: E402

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_order_price", ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)
access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env

PRICE = {"unit_price": 1, "price_type": "標準単価", "amount": 1}
LINE = {"product_code": "PRD-0000000000000001", "quantity": 1}
PLACE = {"institution_code": "1000000001", "destination_code": "1000000001-001"}
ORDER = "/api/internal/orders"
REQUESTS = "/api/internal/order-requests/R00000000001"

# (API, メソッド, パス, 要る項目をそろえた本文)。本文に lines があれば、単価は明細の行に足す
WRITES = [
    ("API-001", "POST", ORDER, {**PLACE, "channel": "電話", "order_type": "通常", "lines": [LINE]}),
    ("API-005", "PUT", f"{ORDER}/J00000000002", {"version": 1, "destination_code": PLACE["destination_code"],
                                                 "lines": [{**LINE, "line_no": 1}]}),
    ("API-006", "POST", f"{ORDER}/J00000000002/cancel", {"version": 1, "cancel_reason": "架空の理由"}),
    ("API-095", "POST", f"{ORDER}/J00000000002/cutoff", {"version": 1, "line_nos": [1], "cutoff_reason": "架空の理由"}),
    ("API-009", "POST", "/api/internal/order-price-checks", {"institution_code": PLACE["institution_code"],
                                                             "lines": [LINE]}),
    ("API-019", "POST", f"{REQUESTS}/correct",
     {"version": 1, "institution_code": "1000000001",
      "lines": [{**LINE, "destination_code": "1000000001-001"}]}),
    ("API-020", "POST", f"{REQUESTS}/cancel", {"version": 1, "reason": "架空の理由"}),
]


def _with_price(body: dict) -> dict:
    if "lines" in body:
        return {**body, "lines": [{**line, **PRICE} for line in body["lines"]]}
    return {**body, **PRICE}


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="受注の機能は未実装")
@pytest.mark.parametrize("api, method, path, body", WRITES, ids=[w[0] for w in WRITES])
def test_UT_1696_営業事務が受注の書き込みに単価を足して送ると断る(env, api, method, path, body):
    clerk = env.login(env.add_user("jimu01", roles=("SALES_ADMIN",)))

    response = clerk.request(method, path, json=_with_price(body))

    assert_error(response, 400, "VALIDATION_ERROR")
    assert env.db.count("order_header") == 0
