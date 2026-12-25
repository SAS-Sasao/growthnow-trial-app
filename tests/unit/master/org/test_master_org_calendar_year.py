"""FN-049 MaintainBusinessCalendar の保存で、送られた年の外の日を断る（UT-1354・1565。INQ-205・DC-199）。

年は任意。送られたときだけ days と delete_dates の日がその年の中にあるかを確かめる。年を送らない呼び方は
確定した試験（test_master_org_calendar.py ほか）が確かめる。
"""
from __future__ import annotations

import pytest

from master_org_support import CALENDAR, add_calendar, add_center, calendar_day, calendar_row, operation_logs, user
from support import assert_error, assert_ok

INVALID = "入力に誤りがあります。印の付いた欄を直してください"


@pytest.fixture
def it_api(env, db):
    add_center(db)
    env.clock.set("2027-10-01T09:00:00+09:00")
    return env.login(user(env, "it01", "IT_ADMIN"))


@pytest.mark.parametrize("day", ["2028-12-31", "2029-01-01"])
def test_UT_1354_年の外の日を保存しない(it_api, db, day):
    """年の境の両側。年の中の最後の日は保存し、年の外の最初の日は断る。"""
    response = it_api.put(CALENDAR, json={"year": 2028, "days": [calendar_day(day, False, "休み")]})
    if day == "2028-12-31":
        assert [(d["calendar_date"], d["version"]) for d in assert_ok(response)["days"]] == [(day, 1)]
        assert calendar_row(db, day)["holiday_name"] == "休み"
    else:
        assert_error(response, 400, "VALIDATION_ERROR", INVALID)
        assert db.count("business_calendar") == 0
        assert operation_logs(db) == []


def test_UT_1565_年の外の日を既定に戻さない(it_api, db):
    add_calendar(db, "2029-01-01", business=False, holiday="元日")
    response = it_api.put(CALENDAR, json={"year": 2028, "delete_dates": ["2029-01-01"]})
    assert_error(response, 400, "VALIDATION_ERROR", INVALID)
    row = calendar_row(db, "2029-01-01")
    assert (row["is_business_day"], row["holiday_name"], row["version"]) == (False, "元日", 1)
    assert operation_logs(db) == []

