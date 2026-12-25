"""API: 暦・発行元・期限の知らせ。"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, Request

from ..bootstrap.master_org import OrgCases
from .common import actor
from .schemas_master_org import BusinessCalendarSave, CenterDaysSave, InvoiceIssuerSave

Year = Annotated[int, Query(ge=2000, le=9999)]
CenterCode = Annotated[str, Query(min_length=1, max_length=4, pattern=r"^[^\x00]*$")]


def build_router(cases: OrgCases) -> APIRouter:
    router = APIRouter()

    @router.get("/api/internal/menu-notices")
    def menu_notices(request: Request):
        return cases.check_sales_license.menu_notices(request.state.principal.user.user_id)

    @router.get("/api/internal/business-calendar")
    def business_calendar(year: Year, center_code: CenterCode):
        return cases.calendar.get(year, center_code)

    @router.put("/api/internal/business-calendar")
    def save_business_calendar(body: BusinessCalendarSave, request: Request):
        days = [day.model_dump() for day in body.days]
        return {"days": cases.calendar.save_business_days(days, body.delete_dates, year=body.year,
                                                          **actor(request))}

    @router.put("/api/internal/center-operating-days")
    def save_center_days(body: CenterDaysSave, request: Request):
        days = [day.model_dump() for day in body.days]
        return {"days": cases.calendar.save_center_days(body.center_code, days, body.delete_dates,
                                                        **actor(request))}

    @router.get("/api/internal/invoice-issuer")
    def invoice_issuer():
        return cases.issuer.get()

    @router.put("/api/internal/invoice-issuer")
    def save_invoice_issuer(body: InvoiceIssuerSave, request: Request):
        values = body.model_dump(exclude={"version"})
        return {"version": cases.issuer.save(values, body.version, **actor(request))}

    return router
