"""要求の本文の形(openapi)。"""
from __future__ import annotations

import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator


def text_field(max_length: int, min_length: int = 1):
    return Annotated[str, StringConstraints(min_length=min_length, max_length=max_length, pattern=r"^[^\x00]*$")]


_CONTROL = r"\x00-\x1f\x7f-\x9f\u2028\u2029"  # 制御文字と改行


def line_field(max_length: int, min_length: int = 1):
    """1 行の文字列。制御文字と改行を受けない。"""
    return Annotated[str, StringConstraints(min_length=min_length, max_length=max_length,
                                            pattern=rf"^[^{_CONTROL}]*$")]


def code_field(max_length: int):
    """URL の道に使うコード。英数字とハイフンだけ。"""
    return Annotated[str, StringConstraints(min_length=1, max_length=max_length, pattern=r"^[A-Za-z0-9-]+$")]


Email = Annotated[str, StringConstraints(max_length=254,
                                         pattern=rf"^[^@\s{_CONTROL}]+@[^@\s{_CONTROL}]+\.[^@\s{_CONTROL}]+$")]
PostalCode = Annotated[str, StringConstraints(max_length=8, pattern=r"^[0-9]{3}-[0-9]{4}$")]
PhoneNo = Annotated[str, StringConstraints(max_length=20, pattern=r"^[0-9-]+$")]
Version = Annotated[int, Field(ge=1, le=2_147_483_647)]
RoleCodes = list[text_field(40)]


class RequestBody(BaseModel):
    """要求の本文の型の元。要求に無い項目(明細の中も)があれば VALIDATION_ERROR で断る(DC-218)。"""

    model_config = ConfigDict(extra="forbid")


class LocalLogin(RequestBody):
    login_id: text_field(254)
    password: text_field(64)


class Logout(RequestBody):
    reason: Literal["操作", "時間切れ"] | None = None


class ResetRequest(RequestBody):
    login_id: text_field(254)


class ResetConfirm(RequestBody):
    token: text_field(200)
    new_password: text_field(256)


class PasswordChange(RequestBody):
    current_password: text_field(64)
    new_password: text_field(256)


class BlankAsAbsent(RequestBody):
    @field_validator("*", mode="before")
    @classmethod
    def blank_is_absent(cls, value):
        return None if value == "" else value


class NewEmployee(BlankAsAbsent):
    employee_name: text_field(60) | None = None
    office_code: text_field(4) | None = None
    email: Email | None = None


class NewContact(BlankAsAbsent):
    institution_code: text_field(10)
    contact_name: text_field(60)
    department_name: text_field(60) | None = None
    email: Email | None = None
    invoice_recipient: bool | None = None


class UserRegister(BlankAsAbsent):
    user_type: Literal["社員", "医療機関担当者"]
    login_id: text_field(254)
    employee_no: text_field(10) | None = None
    employee: NewEmployee | None = None
    contact: NewContact | None = None
    role_codes: RoleCodes


# 変更(API-089)は「送らない」と「空文字」を分ける。空文字を受けるのは空にできる項目だけで、
# 必須の項目の空文字は形の誤り(400)になる。


class EmployeeChange(RequestBody):
    employment_status: Literal["在籍", "退職"] | None = None
    retired_on: dt.date | Literal[""] | None = None
    employee_name: text_field(60) | None = None
    office_code: text_field(4) | None = None
    email: Email | Literal[""] | None = None


class ContactChange(RequestBody):
    contact_status: Literal["担当中", "担当外"] | None = None
    contact_name: text_field(60) | None = None
    department_name: text_field(60, 0) | None = None
    email: Email | None = None  # 医療機関担当者のメールアドレスは必須(SC-22)
    invoice_recipient: bool | None = None


class UserUpdate(RequestBody):
    version: Version
    login_id: text_field(254) | None = None
    contact: ContactChange | None = None
    employee: EmployeeChange | None = None


class RoleAssign(RequestBody):
    version: Version
    role_codes: RoleCodes


class Suspend(RequestBody):
    version: Version
    suspended_on: dt.date


class VersionOnly(RequestBody):
    version: Version
