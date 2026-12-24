"""要求の本文の形(openapi)。"""
from __future__ import annotations

import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator


def _text(max_length: int, min_length: int = 1):
    return Annotated[str, StringConstraints(min_length=min_length, max_length=max_length, pattern=r"^[^\x00]*$")]


Email = Annotated[str, StringConstraints(max_length=254, pattern=r"^[^@\s\x00]+@[^@\s\x00]+\.[^@\s\x00]+$")]
Version = Annotated[int, Field(ge=1, le=2_147_483_647)]
RoleCodes = list[_text(40)]


class LocalLogin(BaseModel):
    login_id: _text(254)
    password: _text(64)


class Logout(BaseModel):
    reason: Literal["操作", "時間切れ"] | None = None


class ResetRequest(BaseModel):
    login_id: _text(254)


class ResetConfirm(BaseModel):
    token: _text(200)
    new_password: _text(256)


class PasswordChange(BaseModel):
    current_password: _text(64)
    new_password: _text(256)


class _Blank(BaseModel):
    @field_validator("*", mode="before")
    @classmethod
    def blank_is_absent(cls, value):
        return None if value == "" else value


class NewEmployee(_Blank):
    employee_name: _text(60) | None = None
    office_code: _text(4) | None = None
    email: Email | None = None


class NewContact(_Blank):
    institution_code: _text(10)
    contact_name: _text(60)
    department_name: _text(60) | None = None
    email: Email | None = None
    invoice_recipient: bool | None = None


class UserRegister(_Blank):
    user_type: Literal["社員", "医療機関担当者"]
    login_id: _text(254)
    employee_no: _text(10) | None = None
    employee: NewEmployee | None = None
    contact: NewContact | None = None
    role_codes: RoleCodes


# 変更(API-089)は「送らない」と「空文字」を分ける。空文字を受けるのは空にできる項目だけで、
# 必須の項目の空文字は形の誤り(400)になる。


class EmployeeChange(BaseModel):
    employment_status: Literal["在籍", "退職"] | None = None
    retired_on: dt.date | Literal[""] | None = None
    employee_name: _text(60) | None = None
    office_code: _text(4) | None = None
    email: Email | Literal[""] | None = None


class ContactChange(BaseModel):
    contact_status: Literal["担当中", "担当外"] | None = None
    contact_name: _text(60) | None = None
    department_name: _text(60, 0) | None = None
    email: Email | None = None  # 医療機関担当者のメールアドレスは必須(SC-22)
    invoice_recipient: bool | None = None


class UserUpdate(BaseModel):
    version: Version
    login_id: _text(254) | None = None
    contact: ContactChange | None = None
    employee: EmployeeChange | None = None


class RoleAssign(BaseModel):
    version: Version
    role_codes: RoleCodes


class Suspend(BaseModel):
    version: Version
    suspended_on: dt.date


class VersionOnly(BaseModel):
    version: Version
