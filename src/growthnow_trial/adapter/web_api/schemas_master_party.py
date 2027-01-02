"""要求の本文の形(openapi): 医療機関・請求先・短期限品了承。

空の文字は「省かれた」と読む(BlankAsAbsent)。形の確認は画面の確認(SC-06・29)と同じ。
"""

from __future__ import annotations

import datetime as dt
from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from ...application.master_app.values import BILLING_TYPES, CLOSING_DAYS, INSTITUTION_TYPES, TRADE_STATUSES
from .schemas import BlankAsAbsent, Email, PhoneNo, PostalCode, Version, code_field, line_field

FullKana = Annotated[str, StringConstraints(min_length=1, max_length=100, pattern=r"^[ァ-ヿ 　]+$")]
# 振込名義カナの文字(画面の kanaError と同じ)
PayerKana = Annotated[str, StringConstraints(min_length=1, max_length=100, pattern=r"^[ァ-ヿｦ-ﾟ 　()（）.．－-]+$")]
InstitutionType = Literal[INSTITUTION_TYPES]
ClosingDay = Literal[CLOSING_DAYS]
TradeStatus = Literal[TRADE_STATUSES]
BillingType = Literal[BILLING_TYPES]


class _InstitutionBody(BlankAsAbsent):
    institution_name: line_field(100)
    institution_name_kana: FullKana
    institution_type: InstitutionType
    billing_code: line_field(10)
    office_code: line_field(4)
    sales_rep_no: line_field(10) | None = None
    closing_day_type: ClosingDay | None = None
    edi_partner_code: line_field(20) | None = None
    postal_code: PostalCode | None = None
    address: line_field(200) | None = None
    phone_no: PhoneNo | None = None
    trade_status: TradeStatus
    trade_stopped_on: dt.date | None = None


class InstitutionRegister(_InstitutionBody):
    institution_code: code_field(10)
    invoice_mail_required: bool = False
    lot_on_invoice: bool = False
    consignment_enabled: bool = False
    web_order_enabled: bool = False
    edi_enabled: bool = False


class InstitutionChange(_InstitutionBody):
    version: Version
    invoice_mail_required: bool | None = None
    lot_on_invoice: bool | None = None
    consignment_enabled: bool | None = None
    web_order_enabled: bool | None = None
    edi_enabled: bool | None = None


class _DestinationBody(BlankAsAbsent):
    destination_name: line_field(100)
    postal_code: PostalCode | None = None
    address: line_field(200)
    phone_no: PhoneNo | None = None
    center_code: line_field(4)
    destination_status: Literal["利用中", "停止"]
    hospital_department_code: line_field(20) | None = None


class DestinationRegister(_DestinationBody):
    destination_code: code_field(14)


class DestinationChange(_DestinationBody):
    version: Version


class LicenseRegister(BlankAsAbsent):
    license_type_code: line_field(4)
    valid_from: dt.date
    valid_to: dt.date
    license_no: line_field(40)
    verified_on: dt.date


class LicenseChange(BlankAsAbsent):
    version: Version
    valid_to: dt.date
    license_no: line_field(40)
    verified_on: dt.date


class CreditLimitSet(BlankAsAbsent):
    version: Version | None = None
    credit_limit: Annotated[int, Field(ge=0, le=999_999_999_999)]


class ShortExpiryConsent(BlankAsAbsent):
    version: Version | None = None
    consent_status: Literal["了承", "取り下げ"]
    consented_on: dt.date
    consenter_title: line_field(60)


class _BillingBody(BlankAsAbsent):
    billing_name: line_field(100)
    billing_type: BillingType
    closing_day_type: ClosingDay | None = None
    attention: line_field(60) | None = None
    postal_code: PostalCode
    address: line_field(200)
    phone_no: PhoneNo | None = None
    invoice_email: Email | None = None
    payer_name_kana: PayerKana | None = None


class BillingRegister(_BillingBody):
    billing_code: code_field(10)


class BillingChange(_BillingBody):
    version: Version
