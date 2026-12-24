"""役割(EN-005)と、役割で使える API(Permission)。"""
from __future__ import annotations

from dataclasses import dataclass

SALES = "SALES"
SALES_ADMIN = "SALES_ADMIN"
LOGISTICS = "LOGISTICS"
ACCOUNTING = "ACCOUNTING"
QA_REGULATORY = "QA_REGULATORY"
IT_ADMIN = "IT_ADMIN"
ACCOUNTING_MANAGER = "ACCOUNTING_MANAGER"
PRODUCT = "PRODUCT"
CONSIGNMENT_SALES = "CONSIGNMENT_SALES"
INVOICE_MAILING = "INVOICE_MAILING"
BRANCH_MANAGER = "BRANCH_MANAGER"
INTERNAL_AUDIT = "INTERNAL_AUDIT"
HOSPITAL_ORDER = "HOSPITAL_ORDER"
HOSPITAL_CONSUMPTION = "HOSPITAL_CONSUMPTION"
HOSPITAL_INVOICE = "HOSPITAL_INVOICE"

EMPLOYEE = "社員"
CONTACT = "医療機関担当者"


@dataclass(frozen=True)
class Role:
    role_code: str
    role_name: str
    user_type: str
    role_description: str | None = None


@dataclass(frozen=True)
class Permission:
    """役割が 2 つ以上あるときは広い方(和)。"""

    role_codes: frozenset[str]

    def allows(self, api_roles: frozenset[str]) -> bool:
        return bool(self.role_codes & api_roles)

    def usable_roles(self, api_roles: frozenset[str]) -> frozenset[str]:
        return self.role_codes & api_roles
