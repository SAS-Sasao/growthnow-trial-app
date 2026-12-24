"""販売許可確認(FN-008)のうち、期限が近い医療機関の一覧とメニューの件数。"""
from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from typing import Protocol

from ...domain.access import DataScope
from ...domain.access.role import BRANCH_MANAGER, SALES, SALES_ADMIN
from ...domain.order import ExpiringLicense, expired_first, notice_limit
from ..common import BusinessError, Clock, business_date

# 販売許可の期限の件数を返す役割(DC-124・DC-191)
LICENSE_COUNT_ROLES = frozenset({SALES_ADMIN, SALES, BRANCH_MANAGER})


class LicenseRepository(Protocol):
    def latest_expiring(self, limit: dt.date, sales_rep_no: str | None) -> list[ExpiringLicense]:
        """医療機関と許可種別ごとの一番遅い有効期限が limit 以前のもの。"""


class CheckSalesLicense:
    def __init__(self, uow_factory: Callable, clock: Clock):
        self.uow_factory = uow_factory
        self.clock = clock

    def list_expiring(self, on: dt.date, sales_rep_no: str | None = None) -> list[ExpiringLicense]:
        with self.uow_factory() as uow:
            return expired_first(uow.licenses.latest_expiring(notice_limit(on), sales_rep_no))

    def menu_notices(self, actor_id: str) -> dict:
        """API-085。件数を返さない役割には項目を出さない。ほかの件数は業務がまだ無いので出さない。"""
        with self.uow_factory() as uow:
            user = uow.users.get(actor_id)
            if user is None:
                raise BusinessError("FORBIDDEN")
            roles = LICENSE_COUNT_ROLES.intersection(uow.users.role_codes(actor_id))
            if not roles:
                return {}
            own, assigned, office = uow.users.scope_sources(user)
            visible = DataScope.decide(roles, own=own, assigned=assigned, office=office).institution_codes
            limit = notice_limit(business_date(self.clock()))
            institutions = {x.institution_code for x in uow.licenses.latest_expiring(limit, None)}
        if visible is not None:
            institutions &= visible
        return {"expiring_licenses": len(institutions)}
