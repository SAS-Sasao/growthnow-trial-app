"""暦に行の無い日の決まり(DC-183)。行がある日は行の値を使う。"""

from __future__ import annotations

import datetime as dt

SATURDAY, SUNDAY = 5, 6


class BusinessCalendar:
    @staticmethod
    def default_business_day(day: dt.date) -> bool:
        """月曜から金曜が営業日。"""
        return day.weekday() < SATURDAY

    @staticmethod
    def default_center_operating(day: dt.date, *, saturday_open: bool, business_day: bool) -> bool:
        """月〜金は営業日カレンダーに従う。土曜はセンターの土曜稼働、日曜は稼働しない。"""
        if day.weekday() == SUNDAY:
            return False
        return saturday_open if day.weekday() == SATURDAY else business_day
