"""組み立て: 初期データ・暦・発行元・期限の知らせ。"""
from __future__ import annotations

from dataclasses import dataclass

from ...application.access_app.scope import visible_institutions
from ...application.billing_app import MaintainInvoiceIssuer
from ...application.master_app.calendar import MaintainBusinessCalendar
from ...application.master_app.initial_data import RegisterInitialData
from ...application.order_app import CheckSalesLicense, NotifyExpiringLicenses
from ..persistence.jobs import SqlJobLog
from ..persistence.locking import AdvisoryJobLock
from ..persistence.master_org import (SqlCalendarRepository, SqlInitialDataRepository, SqlIssuerRepository,
                                      SqlLicenseNoticeRepository)
from .shared import Shared


@dataclass(frozen=True)
class OrgCases:
    """ルータ・app.state・ジョブに渡すユースケース。"""

    calendar: MaintainBusinessCalendar
    issuer: MaintainInvoiceIssuer
    initial_data: RegisterInitialData
    check_sales_license: CheckSalesLicense
    license_notice: NotifyExpiringLicenses

    @property
    def calendar_reader(self) -> MaintainBusinessCalendar:
        """MasterReader の稼働日の実装。"""
        return self.calendar


def compose(shared: Shared) -> OrgCases:
    clock = shared.clock
    journal, lock = SqlJobLog(shared.engine), AdvisoryJobLock(shared.engine)
    licenses = shared.uow_factory(licenses=SqlLicenseNoticeRepository)
    return OrgCases(
        calendar=MaintainBusinessCalendar(shared.uow_factory(calendar=SqlCalendarRepository), clock),
        issuer=MaintainInvoiceIssuer(shared.uow_factory(issuer=SqlIssuerRepository), clock),
        initial_data=RegisterInitialData(shared.uow_factory(initial=SqlInitialDataRepository), journal, lock, clock),
        check_sales_license=CheckSalesLicense(licenses, clock, visible_institutions),
        license_notice=NotifyExpiringLicenses(licenses, journal, lock, clock))
