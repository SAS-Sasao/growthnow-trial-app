"""組み立て: 初期データ・暦・発行元・期限の知らせ。"""
from __future__ import annotations

from dataclasses import dataclass

from ...application.master_app.reader import CenterCalendarSource
from .shared import Shared


@dataclass(frozen=True)
class OrgCases:
    """ルータと app.state に渡すユースケースと、MasterReader の稼働日の実装。"""

    calendar_reader: CenterCalendarSource | None = None
    initial_data: object | None = None  # RegisterInitialData(app.state.initial_data)
    check_sales_license: object | None = None  # CheckSalesLicense(app.state.check_sales_license)


def compose(shared: Shared) -> OrgCases:
    return OrgCases()
