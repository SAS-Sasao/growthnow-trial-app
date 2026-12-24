"""要求の本文の形(openapi): 医療機関・請求先・短期限品了承。

空の文字は「省かれた」と読む(BlankAsAbsent)。形の確認は画面の確認(SC-06・29)と同じ。
"""
from __future__ import annotations

import datetime as dt
from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from .schemas import BlankAsAbsent, Email, Version, text_field

PostalCode = Annotated[str, StringConstraints(max_length=8, pattern=r"^[0-9]{3}-[0-9]{4}$")]
PhoneNo = Annotated[str, StringConstraints(max_length=20, pattern=r"^[0-9-]+$")]
FullKana = Annotated[str, StringConstraints(min_length=1, max_length=100, pattern=r"^[ァ-ヿ 　]+$")]
InstitutionType = Literal["病院", "診療所", "調剤薬局"]
ClosingDay = Literal["月末", "20日", "25日"]
TradeStatus = Literal["取引中", "取引停止"]
BillingType = Literal["医療機関ごと", "法人一括"]


class _InstitutionBody(BlankAsAbsent):
    institution_name: text_field(100)
    institution_name_kana: FullKana
    institution_type: InstitutionType
    billing_code: text_field(10)
    office_code: text_field(4)
    sales_rep_no: text_field(10) | None = None
    closing_day_type: ClosingDay | None = None
    edi_partner_code: text_field(20) | None = None
    postal_code: PostalCode | None = None
    address: text_field(200) | None = None
    phone_no: PhoneNo | None = None
    trade_status: TradeStatus
    trade_stopped_on: dt.date | None = None


class InstitutionRegister(_InstitutionBody):
    institution_code: text_field(10)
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
    destination_name: text_field(100)
    postal_code: PostalCode | None = None
    address: text_field(200)
    phone_no: PhoneNo | None = None
    center_code: text_field(4)
    destination_status: Literal["利用中", "停止"]
    hospital_department_code: text_field(20) | None = None


class DestinationRegister(_DestinationBody):
    destination_code: text_field(14)


class DestinationChange(_DestinationBody):
    version: Version


class LicenseRegister(BlankAsAbsent):
    license_type_code: text_field(4)
    valid_from: dt.date
    valid_to: dt.date
    license_no: text_field(40)
    verified_on: dt.date


class LicenseChange(BlankAsAbsent):
    version: Version
    valid_to: dt.date
    license_no: text_field(40)
    verified_on: dt.date


class CreditLimitSet(BlankAsAbsent):
    version: Version | None = None
    credit_limit: Annotated[int, Field(ge=0, le=999_999_999_999)]


class ShortExpiryConsent(BlankAsAbsent):
    version: Version | None = None
    consent_status: Literal["了承", "取り下げ"]
    consented_on: dt.date
    consenter_title: text_field(60)


class _BillingBody(BlankAsAbsent):
    billing_name: text_field(100)
    billing_type: BillingType
    closing_day_type: ClosingDay | None = None
    attention: text_field(60) | None = None
    postal_code: PostalCode
    address: text_field(200)
    phone_no: PhoneNo | None = None
    invoice_email: Email | None = None
    payer_name_kana: text_field(100) | None = None


class BillingRegister(_BillingBody):
    billing_code: text_field(10)


class BillingChange(_BillingBody):
    version: Version
