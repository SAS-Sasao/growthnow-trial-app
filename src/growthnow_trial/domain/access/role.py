"""役割(EN-005)と、役割で使える API(Permission)。"""

from __future__ import annotations

from dataclasses import dataclass

# 役割コードと利用者区分の値の置き場所は domain.access_codes(ほかの業務も読むため)
from ..access_codes import (
    ACCOUNTING,
    ACCOUNTING_MANAGER,
    BRANCH_MANAGER,
    CONSIGNMENT_SALES,
    CONTACT,
    EMPLOYEE,
    HOSPITAL_CONSUMPTION,
    HOSPITAL_INVOICE,
    HOSPITAL_ORDER,
    INTERNAL_AUDIT,
    INVOICE_MAILING,
    IT_ADMIN,
    LOGISTICS,
    PRODUCT,
    QA_REGULATORY,
    SALES,
    SALES_ADMIN,
)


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
