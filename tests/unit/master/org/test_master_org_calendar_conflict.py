"""FN-049 の版の衝突と戻し（UT-1359〜1363・1448）。"""
from __future__ import annotations

import pytest

from master_org_support import (
    CALENDAR, CENTER_DAYS, add_calendar, add_center, add_center_day, calendar_day, calendar_row, center_day,
    center_row, get_year, history, user,
)
from support import assert_error, assert_ok

CONFLICT = "他の人が先に更新しました。読み直してから、もう一度操作してください"
LOG_FAILED = "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください"


@pytest.fixture
def people(env, db):
    add_center(db)
    env.clock.set("2027-10-01T09:00:00+09:00")
    return {"it": user(env, "it01", "IT_ADMIN"), "it2": user(env, "it02", "IT_ADMIN"),
            "logistics": user(env, "butsuryu01", "LOGISTICS")}


def values(row) -> tuple:
    return row["is_business_day"], row["holiday_name"], row["version"]


def test_UT_1359_1日でも版が違えば全部の日を戻す(env, db, people):
    add_calendar(db, "2028-01-01", False, "元日", version=1)
    add_calendar(db, "2028-01-02", False, None, version=2)
    api = env.login(people["it"])
    response = api.put(CALENDAR, json={"days": [calendar_day("2028-01-01", True, None, 1),
                                                calendar_day("2028-01-02", True, None, 1)]})
    assert_error(response, 409, "VERSION_CONFLICT", CONFLICT)
    assert values(calendar_row(db, "2028-01-01")) == (False, "元日", 1)
    assert values(calendar_row(db, "2028-01-02")) == (False, None, 2)


def test_UT_1360_センター稼働日の版が違えば変えない(env, db, people):
    add_center_day(db, "0001", "2028-01-08", operating=True, version=2)
    api = env.login(people["logistics"])
    response = api.put(CENTER_DAYS, json={"center_code": "0001", "days": [center_day("2028-01-08", False, 1)]})
    assert_error(response, 409, "VERSION_CONFLICT", CONFLICT)
    row = center_row(db, "2028-01-08")
    assert (row["is_operating"], row["version"]) == (True, 2)


def test_UT_1361_同じ保存を2回送ると2回目は衝突(env, db, people):
    add_calendar(db, "2028-01-01", False, "元日", version=1)
    api = env.login(people["it"])
    body = {"days": [calendar_day("2028-01-01", False, "元日（直し）", 1)]}
    first = assert_ok(api.put(CALENDAR, json=body))
    assert first["days"][0]["version"] == 2
    assert_error(api.put(CALENDAR, json=body), 409, "VERSION_CONFLICT", CONFLICT)
    assert values(calendar_row(db, "2028-01-01")) == (False, "元日（直し）", 2)
    assert db.count("business_calendar") == 1
    assert [(h["operation"], h["holiday_name"]) for h in history(db, "business_calendar")] \
        == [("更新", "元日（直し）")]


def test_UT_1362_操作記録を書けないと2日とも変えない(env, db, people):
    add_calendar(db, "2028-01-01", False, "元日", version=1)
    api = env.login(people["it"])
    db.break_operation_log()
    response = api.put(CALENDAR, json={"days": [calendar_day("2028-01-01", True, None, 1),
                                                calendar_day("2028-01-02")]})
    assert_error(response, 500, "OPERATION_LOG_FAILED", LOG_FAILED)
    assert values(calendar_row(db, "2028-01-01")) == (False, "元日", 1)
    assert calendar_row(db, "2028-01-02") is None


def test_UT_1363_操作記録を書けないとセンター稼働日を変えない(env, db, people):
    add_center_day(db, "0001", "2028-01-08", operating=False, version=1)
    api = env.login(people["logistics"])
    db.break_operation_log()
    response = api.put(CENTER_DAYS, json={"center_code": "0001", "days": [center_day("2028-01-08", True, 1)]})
    assert_error(response, 500, "OPERATION_LOG_FAILED", LOG_FAILED)
    row = center_row(db, "2028-01-08")
    assert (row["is_operating"], row["version"]) == (False, 1)


def test_UT_1448_行の無い日を2人が作ると後の人は衝突(env, db, people):
    first, second = env.login(people["it"]), env.login(people["it2"])
    get_year(first, 2028)
    get_year(second, 2028)
    assert_ok(first.put(CALENDAR, json={"days": [calendar_day("2028-01-01", False, "元日")]}))
    response = second.put(CALENDAR, json={"days": [calendar_day("2028-01-01", True, None)]})
    assert_error(response, 409, "VERSION_CONFLICT", CONFLICT)
    assert values(calendar_row(db, "2028-01-01")) == (False, "元日", 1)
