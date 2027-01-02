"""API: 医療機関・請求先・短期限品了承(API-038〜051)・コード一覧(API-062)。"""

from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Query, Request

from ...application.common import invalid
from ...application.master_app import billing_parties, institutions
from ...application.master_app.values import BILLING_TYPES, CLOSING_DAYS, GROUP, INSTITUTION_TYPES, TRADE_STATUSES
from ..bootstrap.master_party import PartyCases
from . import schemas_master_party as schemas
from .common import Page, Size, actor, choice, choices, data_scope, page_body, role_codes, sort_keys, without_none

_INSTITUTIONS = "/api/internal/institutions"
_BILLING = "/api/internal/billing-parties"


def build_router(cases: PartyCases) -> APIRouter:
    router = APIRouter()
    _institution_routes(router, cases)
    _part_routes(router, cases)
    _billing_routes(router, cases)

    @router.get("/api/internal/codes/{code_kind}")
    def codes(code_kind: str):
        return {"items": [_code_item(row) for row in cases.codes.list(code_kind)]}

    return router


def _institution_routes(router: APIRouter, cases: PartyCases) -> None:
    @router.get(_INSTITUTIONS)
    def search(
        request: Request,
        institution_code: str | None = Query(None, max_length=10),
        keyword: str | None = Query(None, max_length=200),
        office_code: str | None = Query(None, max_length=4),
        sales_rep_no: str | None = Query(None, max_length=10),
        trade_status: str | None = None,
        billing_code: str | None = Query(None, max_length=10),
        closing_day_type: str | None = None,
        license_valid_to_from: dt.date | None = None,
        license_valid_to_to: dt.date | None = None,
        consignment_enabled: bool | None = None,
        page: Page = 1,
        size: Size = 50,
        sort: str | None = None,
    ):
        types = tuple(t for v in request.query_params.getlist("institution_type") for t in v.split(",") if t)
        choices("institution_type", types, INSTITUTION_TYPES)
        choice("trade_status", trade_status, TRADE_STATUSES)
        choice("closing_day_type", closing_day_type, CLOSING_DAYS)
        if license_valid_to_from and license_valid_to_to and license_valid_to_from > license_valid_to_to:
            raise invalid("license_valid_to_to", "開始より後の日を入れてください")
        criteria = institutions.InstitutionCriteria(
            scope=data_scope(request),
            sort=sort_keys(sort, institutions.SORT_KEYS, (("institution_code", False),)),
            institution_code=institution_code,
            keyword=keyword,
            institution_types=types,
            office_code=office_code,
            sales_rep_no=sales_rep_no,
            trade_status=trade_status,
            billing_code=billing_code,
            closing_day_type=closing_day_type,
            consignment_enabled=consignment_enabled,
            license_from=license_valid_to_from,
            license_to=license_valid_to_to,
        )
        rows, total = cases.institutions.search(criteria, page=page, size=size)
        return page_body([without_none(row) for row in rows], page, size, total)

    @router.post(_INSTITUTIONS, status_code=201)
    def register(body: schemas.InstitutionRegister, request: Request):
        return cases.institutions.register(body.model_dump(), **actor(request))

    @router.get(_INSTITUTIONS + "/{institution_code}")
    def view(institution_code: str, request: Request):
        return _institution_view(cases.institutions.view(institution_code, scope=data_scope(request), **actor(request)))

    @router.put(_INSTITUTIONS + "/{institution_code}")
    def change(institution_code: str, body: schemas.InstitutionChange, request: Request):
        values = body.model_dump(exclude={"version"})
        return cases.institutions.change(
            institution_code, body.version, values, role_codes=role_codes(request), **actor(request)
        )


def _part_routes(router: APIRouter, cases: PartyCases) -> None:
    base = _INSTITUTIONS + "/{institution_code}"

    @router.post(base + "/destinations", status_code=201)
    def add_destination(institution_code: str, body: schemas.DestinationRegister, request: Request):
        return cases.institutions.add_destination(institution_code, body.model_dump(), **actor(request))

    @router.put("/api/internal/destinations/{destination_code}")
    def change_destination(destination_code: str, body: schemas.DestinationChange, request: Request):
        return cases.institutions.change_destination(
            destination_code, body.version, body.model_dump(exclude={"version"}), **actor(request)
        )

    @router.post(base + "/licenses", status_code=201)
    def add_license(institution_code: str, body: schemas.LicenseRegister, request: Request):
        return cases.institutions.add_license(institution_code, body.model_dump(), **actor(request))

    @router.put(base + "/licenses/{license_type_code}/{valid_from}")
    def change_license(
        institution_code: str,
        license_type_code: str,
        valid_from: dt.date,
        body: schemas.LicenseChange,
        request: Request,
    ):
        key = {"institution_code": institution_code, "license_type_code": license_type_code, "valid_from": valid_from}
        return cases.institutions.change_license(
            key, body.version, body.model_dump(exclude={"version"}), **actor(request)
        )

    @router.put(base + "/credit-limit")
    def credit_limit(institution_code: str, body: schemas.CreditLimitSet, request: Request):
        return cases.institutions.set_credit_limit(institution_code, body.version, body.credit_limit, **actor(request))

    @router.put(base + "/short-expiry-consent")
    def short_expiry_consent(institution_code: str, body: schemas.ShortExpiryConsent, request: Request):
        return cases.consent.record(
            institution_code, body.version, body.model_dump(exclude={"version"}), **actor(request)
        )


def _billing_routes(router: APIRouter, cases: PartyCases) -> None:
    @router.get(_BILLING)
    def search(
        request: Request,
        billing_code: str | None = Query(None, max_length=10),
        keyword: str | None = Query(None, max_length=100),
        billing_type: str | None = None,
        page: Page = 1,
        size: Size = 50,
        sort: str | None = None,
    ):
        choice("billing_type", billing_type, BILLING_TYPES)
        criteria = billing_parties.BillingCriteria(
            sort=sort_keys(sort, billing_parties.SORT_KEYS, (("billing_code", False),)),
            billing_code=billing_code,
            keyword=keyword,
            billing_type=billing_type,
        )
        rows, total = cases.billing_parties.search(criteria, page=page, size=size, **actor(request))
        return page_body([without_none(row) for row in rows], page, size, total)

    @router.post(_BILLING, status_code=201)
    def register(body: schemas.BillingRegister, request: Request):
        return cases.billing_parties.register(body.model_dump(), **actor(request))

    @router.get(_BILLING + "/{billing_code}")
    def view(billing_code: str, request: Request):
        found = cases.billing_parties.view(billing_code, **actor(request))
        keys = (
            "billing_code",
            "billing_name",
            "billing_type",
            "closing_day_type",
            "attention",
            "postal_code",
            "address",
            "phone_no",
            "invoice_email",
            "payer_name_kana",
            "version",
        )
        return {**_pick(found["billing"], keys), "institutions": [without_none(row) for row in found["institutions"]]}

    @router.put(_BILLING + "/{billing_code}")
    def change(billing_code: str, body: schemas.BillingChange, request: Request):
        return cases.billing_parties.change(
            billing_code, body.version, body.model_dump(exclude={"version"}), **actor(request)
        )


def _pick(row: dict, keys: tuple[str, ...]) -> dict:
    return {key: row[key] for key in keys if row.get(key) is not None}


def _code_item(row: dict) -> dict:
    item = without_none(row)
    if "tax_rate" in item:
        item["tax_rate"] = float(item["tax_rate"])
    return item


_INSTITUTION_KEYS = (
    "institution_code",
    "institution_name",
    "institution_name_kana",
    "institution_type",
    "billing_code",
    "office_code",
    "sales_rep_no",
    "closing_day_type",
    "invoice_mail_required",
    "lot_on_invoice",
    "consignment_enabled",
    "web_order_enabled",
    "edi_enabled",
    "edi_partner_code",
    "postal_code",
    "address",
    "phone_no",
    "trade_status",
    "trade_stopped_on",
    "version",
)
_DESTINATION_KEYS = (
    "destination_code",
    "destination_name",
    "postal_code",
    "address",
    "phone_no",
    "center_code",
    "destination_status",
    "hospital_department_code",
    "version",
)
_LICENSE_KEYS = ("license_type_code", "valid_from", "valid_to", "license_no", "verified_on", "verified_by", "version")


def _institution_view(view: dict) -> dict:
    billing, credit = view["billing"], view["credit_limit"]
    limit = {
        "billing_code": billing["billing_code"],
        "billing_type": billing["billing_type"],
        "shared": billing["billing_type"] == GROUP,
        "member_institution_count": view["member_count"],
    }
    if credit is not None:
        limit.update(_pick(credit, ("set_on", "set_by", "version")), credit_limit=int(credit["credit_limit"]))
    result = _pick(view["institution"], _INSTITUTION_KEYS)
    result["destinations"] = [_pick(row, _DESTINATION_KEYS) for row in view["destinations"]]
    result["licenses"] = [_pick(row, _LICENSE_KEYS) for row in view["licenses"]]
    result["credit_limit"] = limit
    if view["consent"] is not None:
        result["short_expiry_consent"] = _pick(
            view["consent"], ("consent_status", "consented_on", "consenter_title", "version")
        )
    return result
