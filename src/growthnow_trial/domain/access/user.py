"""利用者(EN-004)。"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from .role import CONTACT, EMPLOYEE

BATCH_USER_ID = "BATCH"
ACTIVE = "利用中"
SUSPENDED = "停止"
RETIRED = "退職"
NOT_IN_CHARGE = "担当外"


def is_no_longer_working(profile: dict) -> bool:
    """退職の社員と担当外の医療機関担当者は、利用を止めて再開もしない(DC-193)。"""
    return profile.get("employment_status") == RETIRED or profile.get("contact_status") == NOT_IN_CHARGE


@dataclass(frozen=True)
class User:
    user_id: str
    user_type: str
    employee_no: str | None
    contact_no: str | None
    login_id: str
    user_status: str
    version: int
    mfa_required: bool = False
    suspended_on: dt.date | None = None
    last_login_at: dt.datetime | None = None

    @property
    def is_suspended(self) -> bool:
        return self.user_status == SUSPENDED

    @property
    def is_batch(self) -> bool:
        """バッチ用の利用者はログインできず、管理の操作の対象にしない(DC-189)。"""
        return self.user_id == BATCH_USER_ID or self.user_type not in (EMPLOYEE, CONTACT)

    @property
    def is_contact(self) -> bool:
        return self.user_type == CONTACT
