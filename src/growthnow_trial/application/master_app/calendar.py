"""営業日カレンダーとセンター稼働日の取得・登録(FN-049)。MasterReader の稼働日の実装でもある。"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Sequence
from typing import Protocol

from ...domain.master.business_calendar import BusinessCalendar
from ..audit_app import UPDATE, record_change
from ..common import Actor, BusinessError, Clock, ConcurrencyConflict, DuplicateKey, invalid
from .calendar_log import log_detail, log_key

FUNCTION = "FN-049"
BUSINESS_TABLE, CENTER_TABLE = "business_calendar", "center_operating_day"


class CalendarRepository(Protocol):
    def center(self, center_code: str) -> dict | None: ...

    def business_days(self, first: dt.date, last: dt.date) -> dict[dt.date, dict]: ...

    def center_days(self, center_code: str, first: dt.date, last: dt.date) -> dict[dt.date, dict]: ...

    def save_day(self, table: str, key: dict, values: dict, actor: Actor, version: int | None) -> int: ...

    def delete_day(self, table: str, key: dict) -> None: ...


def _require_center(repository: CalendarRepository, center_code: str) -> dict:
    center = repository.center(center_code)
    if center is None:
        raise BusinessError("MASTER_NOT_FOUND")
    return center


def _check_dates(days: Sequence[dict], delete_dates: Sequence[dt.date]) -> None:
    dates = [day["calendar_date"] for day in days]
    if not dates and not delete_dates:
        raise invalid("days", "変える日か、既定に戻す日を入れてください")
    if len(set(dates)) != len(dates):
        raise invalid("days", "同じ日付が重なっています")
    if set(dates) & set(delete_dates):
        raise invalid("delete_dates", "変える日と同じ日付があります")


def _check_year(year: int | None, days: Sequence[dict], delete_dates: Sequence[dt.date]) -> None:
    """年が送られたときだけ、変える日と消す日がその年の中にあるかを確かめる（INQ-205・DC-199）。"""
    if year is None:
        return
    if any(day["calendar_date"].year != year for day in days):
        raise invalid("days", "対象の年の中の日を入れてください")
    if any(date.year != year for date in delete_dates):
        raise invalid("delete_dates", "対象の年の中の日を入れてください")


def _shown(day: dt.date, row: dict | None, values: dict) -> dict:
    """行の無い日は版を付けず、既定の印を付ける。"""
    item = {"calendar_date": day, **values, "is_default": row is None}
    if row is not None:
        item["version"] = row["version"]
    return item


def _default_values(day: dt.date, center: dict | None, business: dict | None) -> dict:
    """行の無い日の値。center があればセンター稼働日、business はその日の営業日の行。"""
    is_business = business["is_business_day"] if business else BusinessCalendar.default_business_day(day)
    if center is None:
        return {"is_business_day": is_business, "holiday_name": None}
    return {
        "is_operating": BusinessCalendar.default_center_operating(
            day, saturday_open=center["saturday_open"], business_day=is_business
        )
    }


def _changed_items(
    repository: CalendarRepository, center: dict | None, days: Sequence[dict], items: tuple[str, ...]
) -> dict[dt.date, list[str]]:
    """書く前に呼ぶ。日付ごとの、今の値(行が無ければ既定)から変わる項目。"""
    if not days:
        return {}
    dates = [day["calendar_date"] for day in days]
    business = repository.business_days(min(dates), max(dates))
    rows = business if center is None else repository.center_days(center["center_code"], min(dates), max(dates))
    changed = {}
    for day in days:
        date = day["calendar_date"]
        before = rows.get(date) or _default_values(date, center, business.get(date))
        changed[date] = [name for name in items if day[name] != before[name]]
    return changed


class MaintainBusinessCalendar:
    def __init__(self, uow_factory: Callable, clock: Clock):
        self.uow_factory = uow_factory
        self.clock = clock

    def get(self, year: int, center_code: str) -> dict:
        first, last = dt.date(year, 1, 1), dt.date(year, 12, 31)
        with self.uow_factory() as uow:
            center = _require_center(uow.calendar, center_code)
            business = uow.calendar.business_days(first, last)
            operating = uow.calendar.center_days(center_code, first, last)
        days, center_days = [], []
        for offset in range((last - first).days + 1):
            day = first + dt.timedelta(days=offset)
            row = business.get(day)
            is_business = row["is_business_day"] if row else BusinessCalendar.default_business_day(day)
            days.append(
                _shown(day, row, {"is_business_day": is_business, "holiday_name": row["holiday_name"] if row else None})
            )
            center_row = operating.get(day)
            is_operating = (
                center_row["is_operating"]
                if center_row
                else BusinessCalendar.default_center_operating(
                    day, saturday_open=center["saturday_open"], business_day=is_business
                )
            )
            center_days.append(_shown(day, center_row, {"is_operating": is_operating}))
        return {"year": year, "days": days, "center_code": center_code, "center_operating_days": center_days}

    def is_center_operating(self, center_code: str, on: dt.date) -> bool:
        with self.uow_factory() as uow:
            center = _require_center(uow.calendar, center_code)
            row = uow.calendar.center_days(center_code, on, on).get(on)
            if row is not None:
                return row["is_operating"]
            business = uow.calendar.business_days(on, on).get(on)
        is_business = business["is_business_day"] if business else BusinessCalendar.default_business_day(on)
        return BusinessCalendar.default_center_operating(
            on, saturday_open=center["saturday_open"], business_day=is_business
        )

    def save_business_days(
        self,
        days: Sequence[dict],
        delete_dates: Sequence[dt.date],
        *,
        actor_id: str,
        client_address: str | None,
        year: int | None = None,
    ) -> list[dict]:
        _check_year(year, days, delete_dates)
        return self._save(
            BUSINESS_TABLE,
            {},
            days,
            delete_dates,
            ("is_business_day", "holiday_name"),
            actor_id=actor_id,
            client_address=client_address,
        )

    def save_center_days(
        self,
        center_code: str,
        days: Sequence[dict],
        delete_dates: Sequence[dt.date],
        *,
        actor_id: str,
        client_address: str | None,
    ) -> list[dict]:
        return self._save(
            CENTER_TABLE,
            {"center_code": center_code},
            days,
            delete_dates,
            ("is_operating",),
            actor_id=actor_id,
            client_address=client_address,
        )

    def _save(
        self,
        table: str,
        base_key: dict,
        days,
        delete_dates,
        items: tuple[str, ...],
        *,
        actor_id: str,
        client_address: str | None,
    ) -> list[dict]:
        """変えた日と消した日の全部と操作記録を 1 つの取引にする。1 日でも版が違えば全部戻る。"""
        _check_dates(days, delete_dates)
        actor = Actor(actor_id, FUNCTION)
        deleted = sorted(set(delete_dates))
        saved = []
        try:
            with self.uow_factory() as uow:
                center = _require_center(uow.calendar, base_key["center_code"]) if base_key else None
                changed = _changed_items(uow.calendar, center, days, items)
                # 日付の順に書く(同時の保存どうしの行き詰まりを避ける)
                for day in sorted(days, key=lambda d: d["calendar_date"]):
                    version = uow.calendar.save_day(
                        table,
                        {**base_key, "calendar_date": day["calendar_date"]},
                        {name: day[name] for name in items},
                        actor,
                        day.get("version"),
                    )
                    saved.append({"calendar_date": day["calendar_date"], "version": version})
                for date in deleted:
                    uow.calendar.delete_day(table, {**base_key, "calendar_date": date})
                record_change(
                    uow,
                    self.clock,
                    actor_id=actor_id,
                    client_address=client_address,
                    operation_type=UPDATE,
                    function_id=FUNCTION,
                    table=table,
                    key=log_key(base_key.get("center_code"), [*changed, *deleted]),
                    detail=log_detail(changed, deleted),
                )
        except DuplicateKey as error:  # 行の無い日を、ほかの人が先に作った
            raise ConcurrencyConflict() from error
        return saved
