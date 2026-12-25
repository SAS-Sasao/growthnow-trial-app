"""MasterReader の稼働日の判定(DC-121・DC-135・DC-183)。DB を使わない。"""
from __future__ import annotations

import datetime as dt

import pytest

from growthnow_trial.application.common import BusinessError
from growthnow_trial.application.master_app.calendar import MaintainBusinessCalendar

SAT, SUN, MON, TUE = (dt.date(2028, 1, day) for day in (8, 9, 10, 11))


class _Calendar:
    def __init__(self, saturday_open, business=None, center_days=None):
        self.centers = {"0001": {"saturday_open": saturday_open}}
        self.business, self.operating = business or {}, center_days or {}

    def center(self, code):
        return self.centers.get(code)

    def business_days(self, first, last):
        return {day: {"is_business_day": value} for day, value in self.business.items() if first <= day <= last}

    def center_days(self, code, first, last):
        return {day: {"is_operating": value} for day, value in self.operating.items() if first <= day <= last}


class _Uow:
    def __init__(self, calendar):
        self.calendar = calendar

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return None


def _reader(**kwargs):
    return MaintainBusinessCalendar(lambda: _Uow(_Calendar(**kwargs)), clock=None)


@pytest.mark.parametrize("saturday_open", [True, False])
def test_行の無い日は平日が稼働し土曜はセンターに従い日曜は休む(saturday_open):
    reader = _reader(saturday_open=saturday_open)
    assert [reader.is_center_operating("0001", day) for day in (SAT, SUN, TUE)] == [saturday_open, False, True]


def test_平日は暦に従いセンター稼働日の行があれば行の値を使う():
    reader = _reader(saturday_open=True, business={MON: False}, center_days={SUN: True, SAT: False})
    assert [reader.is_center_operating("0001", day) for day in (SAT, SUN, MON)] == [False, True, False]


def test_無い物流センターはMASTER_NOT_FOUND():
    with pytest.raises(BusinessError) as caught:
        _reader(saturday_open=True).is_center_operating("9999", TUE)
    assert caught.value.code == "MASTER_NOT_FOUND"
