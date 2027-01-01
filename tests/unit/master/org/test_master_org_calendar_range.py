"""FN-049 MaintainBusinessCalendar.get の対象の年の範囲（UT-1648・1649。DC-208。INQ-133 は回答待ち）。"""
from __future__ import annotations

import pytest

from master_org_support import CALENDAR, add_center, user
from support import assert_error, assert_ok

INVALID = "入力に誤りがあります。印の付いた欄を直してください"


@pytest.fixture
def it_api(env, db):
    add_center(db)
    env.clock.set("2027-10-01T09:00:00+09:00")
    return env.login(user(env, "it01", "IT_ADMIN"))


@pytest.mark.parametrize("year,count", [(2000, 366), (9999, 365)])
def test_UT_1648_範囲の端の年は1年分を返す(it_api, year, count):
    body = assert_ok(it_api.get(CALENDAR, params={"year": year, "center_code": "0001"}))
    for items in (body["days"], body["center_operating_days"]):
        assert len(items) == count
        assert (items[0]["calendar_date"], items[-1]["calendar_date"]) == (f"{year}-01-01", f"{year}-12-31")
        assert all(item["is_default"] for item in items)


@pytest.mark.parametrize("year", [1999, 10000])
def test_UT_1649_範囲の外の年は暦を返さない(it_api, year):
    response = it_api.get(CALENDAR, params={"year": year, "center_code": "0001"})
    assert_error(response, 400, "VALIDATION_ERROR", INVALID)
    assert "days" not in response.json()
