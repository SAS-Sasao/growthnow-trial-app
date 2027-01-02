"""要求の本文の形(openapi): 暦・発行元・期限の知らせ。"""

from __future__ import annotations

import datetime as dt
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StringConstraints

from .schemas import BlankAsAbsent, PhoneNo, PostalCode, RequestBody, Version, line_field

HolidayName = line_field(40)
Days = Field(default_factory=list, max_length=366)


class BusinessDay(BlankAsAbsent):
    calendar_date: dt.date
    is_business_day: StrictBool
    holiday_name: HolidayName | None = None
    version: Version | None = None


class CenterDay(RequestBody):
    calendar_date: dt.date
    is_operating: StrictBool
    version: Version | None = None


class BusinessCalendarSave(RequestBody):
    year: Annotated[int, Field(ge=2000, le=9999)] | None = None
    days: list[BusinessDay] = Days
    delete_dates: list[dt.date] = Days


class CenterDaysSave(RequestBody):
    center_code: line_field(4)
    days: list[CenterDay] = Days
    delete_dates: list[dt.date] = Days


class InvoiceIssuerSave(RequestBody):
    version: Version | None = None
    issuer_name: line_field(100)
    postal_code: PostalCode
    address: line_field(200)
    phone_no: PhoneNo
    registration_no: Annotated[str, StringConstraints(pattern=r"^T[0-9]{13}$")]
    bank_name: line_field(60)
    bank_branch_name: line_field(60)
    deposit_type: Literal["普通", "当座"]
    account_no: Annotated[str, StringConstraints(max_length=8, pattern=r"^[0-9]+$")]
    account_holder: line_field(100)
    payment_due_months: Annotated[int, Field(ge=0, le=2_147_483_647)]
