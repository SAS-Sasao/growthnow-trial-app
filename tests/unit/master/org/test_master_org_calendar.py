"""FN-049 MaintainBusinessCalendar の取得・登録・権限（UT-1352・1353・1355〜1358・1444〜1447）。"""
from __future__ import annotations

import datetime as dt

import pytest

from master_org_support import (
    CALENDAR, CENTER_DAYS, add_calendar, add_center, add_center_day, by_date, calendar_day, calendar_row,
    center_day, center_row, get_year, history, operation_logs, user,
)
from support import assert_error, assert_ok

FORBIDDEN = "この操作をする権限がありません"
INVALID = "入力に誤りがあります。印の付いた欄を直してください"


@pytest.fixture
def people(env, db):
    add_center(db)
    env.clock.set("2027-10-01T09:00:00+09:00")
    return {"it": user(env, "it01", "IT_ADMIN"), "logistics": user(env, "butsuryu01", "LOGISTICS")}


def test_UT_1352_行の無い年は全部の日を既定で返す(env, people):
    body = get_year(env.login(people["it"]), 2030)
    days, center = body["days"], body["center_operating_days"]
    assert (len(days), len(center), body["center_code"]) == (365, 365, "0001")
    assert all(d["is_default"] is True and d.get("version") is None for d in days + center)
    for day in days:
        weekday = dt.date.fromisoformat(day["calendar_date"]).weekday() < 5
        assert day["is_business_day"] is weekday, day


def test_UT_1353_無い日を保存すると1行できる(env, db, people):
    api = env.login(people["it"])
    body = assert_ok(api.put(CALENDAR, json={"days": [calendar_day("2028-01-01", False, "元日")]}))
    assert [(d["calendar_date"], d["version"]) for d in body["days"]] == [("2028-01-01", 1)]
    row = calendar_row(db, "2028-01-01")
    assert (row["is_business_day"], row["holiday_name"], row["version"]) == (False, "元日", 1)
    assert db.count("business_calendar") == 1
    assert [(r["user_id"], r["result"]) for r in operation_logs(db)] == [("it01", "成功")]
    assert [(h["operation"], h["holiday_name"]) for h in history(db, "business_calendar")] == [("登録", "元日")]


@pytest.mark.parametrize("length", [40, 41])
def test_UT_1355_祝日名は40字まで(env, db, people, length):
    api = env.login(people["it"])
    response = api.put(CALENDAR, json={"days": [calendar_day("2028-01-01", False, "祝" * length)]})
    if length == 40:
        assert_ok(response)
        assert calendar_row(db, "2028-01-01")["holiday_name"] == "祝" * 40
    else:
        assert_error(response, 400, "VALIDATION_ERROR", INVALID)
        assert db.count("business_calendar") == 0


def test_UT_1356_無い物流センターの稼働日は保存しない(env, db, people):
    api = env.login(people["logistics"])
    response = api.put(CENTER_DAYS, json={"center_code": "9999", "days": [center_day("2028-01-08")]})
    assert_error(response, 422, "MASTER_NOT_FOUND", "マスタに無いコードです")
    assert db.count("center_operating_day") == 0


def test_UT_1357_物流部は営業日カレンダーを直せないがセンター稼働日は直せる(env, db, people):
    api = env.login(people["logistics"])
    assert_error(api.put(CALENDAR, json={"days": [calendar_day("2028-01-01")]}), 403, "FORBIDDEN", FORBIDDEN)
    assert db.count("business_calendar") == 0
    assert_ok(api.put(CENTER_DAYS, json={"center_code": "0001", "days": [center_day("2028-01-08")]}))
    assert center_row(db, "2028-01-08")["is_operating"] is True


def test_UT_1358_情報システム部はセンター稼働日を直せない(env, db, people):
    add_center_day(db, "0001", "2028-01-08", operating=False)
    api = env.login(people["it"])
    response = api.put(CENTER_DAYS, json={"center_code": "0001", "days": [center_day("2028-01-08", True, 1)]})
    assert_error(response, 403, "FORBIDDEN", FORBIDDEN)
    row = center_row(db, "2028-01-08")
    assert (row["is_operating"], row["version"]) == (False, 1)


def test_UT_1444_既定に戻す日は行を消し無い日は何もしない(env, db, people):
    add_calendar(db, "2028-01-01", False, "元日")
    api = env.login(people["it"])
    assert_ok(api.put(CALENDAR, json={"days": [], "delete_dates": ["2028-01-01", "2028-01-04"]}))
    assert db.count("business_calendar") == 0
    day = by_date(get_year(api, 2028)["days"])["2028-01-01"]
    assert day["is_default"] is True and day.get("version") is None
    assert [(h["operation"], h["calendar_date"], h["holiday_name"]) for h in history(db, "business_calendar")] \
        == [("削除", dt.date(2028, 1, 1), "元日")]


def test_UT_1445_センター稼働日を既定に戻すと土曜稼働に従う(env, db, people):
    add_center_day(db, "0001", "2028-01-08", operating=False)
    api = env.login(people["logistics"])
    assert_ok(api.put(CENTER_DAYS, json={"center_code": "0001", "days": [], "delete_dates": ["2028-01-08"]}))
    assert db.count("center_operating_day") == 0
    day = by_date(get_year(api, 2028)["center_operating_days"])["2028-01-08"]
    assert (day["is_operating"], day["is_default"]) == (True, True)


def test_UT_1446_土曜稼働のセンターは土曜だけ稼働する(env, people):
    body = get_year(env.login(people["logistics"]), 2028)
    center, days = by_date(body["center_operating_days"]), by_date(body["days"])
    assert center["2028-01-08"]["is_operating"] is True
    assert center["2028-01-09"]["is_operating"] is False
    assert days["2028-01-08"]["is_business_day"] is False
    assert days["2028-01-09"]["is_business_day"] is False


def test_UT_1447_無い物流センターの取得は422(env, people):
    response = env.login(people["it"]).get(CALENDAR, params={"year": 2028, "center_code": "9999"})
    assert_error(response, 422, "MASTER_NOT_FOUND", "マスタに無いコードです")
