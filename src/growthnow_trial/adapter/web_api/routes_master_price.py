"""API: 商品・標準単価・契約単価(API-052〜061)。"""

from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Query, Request

from ...application.common import invalid
from ...application.master_app.price_ports import (
    CONTRACT_SORT_KEYS,
    PRODUCT_SORT_KEYS,
    ContractCriteria,
    ContractKey,
    ProductCriteria,
)
from ...application.master_app.values import APPROVAL_STATUSES, SALES_STATUSES
from ..bootstrap.master_price import PriceCases
from . import schemas
from . import schemas_master_price as body_of
from .common import Page, Size, actor, choice, choices, data_scope, page_body, sort_keys, without_none

PRODUCTS = "/api/internal/products"
CONTRACTS = "/api/internal/contract-prices"
CONTRACT = CONTRACTS + "/{institution_code}/{product_code}/{valid_from}"


def _selected(value: str | None) -> tuple[str, ...]:
    """複数選択の条件(カンマ区切り)。"""
    return tuple(part for part in (value or "").split(",") if part)


def build_router(cases: PriceCases) -> APIRouter:
    router = APIRouter()
    _product_routes(router, cases)
    _contract_routes(router, cases)
    return router


def _product_routes(router: APIRouter, cases: PriceCases) -> None:
    @router.get(PRODUCTS)
    def search_products(
        product_code: str | None = Query(None, max_length=20),
        keyword: str | None = Query(None, max_length=200),
        maker_name: str | None = Query(None, max_length=100),
        gtin: str | None = Query(None, max_length=14),
        class_code: str | None = None,
        sales_status: str | None = None,
        page: Page = 1,
        size: Size = 50,
        sort: str | None = None,
    ):
        choice("sales_status", sales_status, SALES_STATUSES)
        criteria = ProductCriteria(
            product_code=product_code,
            keyword=keyword,
            maker_name=maker_name,
            gtin=gtin,
            class_codes=_selected(class_code),
            sales_status=sales_status,
            sort=sort_keys(sort, PRODUCT_SORT_KEYS, ()),
        )
        rows, total = cases.products.search(criteria, page=page, size=size)
        return page_body([without_none(row) for row in rows], page, size, total)

    @router.post(PRODUCTS, status_code=201)
    def register_product(body: body_of.ProductRegister, request: Request):
        values = body.model_dump()
        return cases.products.register(values.pop("product_code"), values, **actor(request))

    @router.get(PRODUCTS + "/{product_code}")
    def view_product(product_code: str):
        product = cases.products.view(product_code)
        product["standard_prices"] = [without_none(row) for row in product["standard_prices"]]
        return without_none(product)

    @router.put(PRODUCTS + "/{product_code}")
    def update_product(product_code: str, body: body_of.ProductUpdate, request: Request):
        values = body.model_dump()
        return cases.products.update(product_code, values, version=values.pop("version"), **actor(request))

    @router.post(PRODUCTS + "/{product_code}/standard-prices", status_code=201)
    def add_standard_price(product_code: str, body: body_of.StandardPriceRegister, request: Request):
        return cases.products.add_standard_price(
            product_code,
            valid_from=body.valid_from,
            valid_to=body.valid_to,
            price=body.standard_price,
            **actor(request),
        )


def _contract_routes(router: APIRouter, cases: PriceCases) -> None:
    @router.get(CONTRACTS)
    def search_contracts(
        request: Request,
        institution_code: str | None = Query(None, max_length=10),
        product_code: str | None = Query(None, max_length=20),
        valid_on: dt.date | None = None,
        valid_from_from: dt.date | None = None,
        valid_from_to: dt.date | None = None,
        approval_status: str | None = None,
        entered_by: str | None = Query(None, max_length=36),
        page: Page = 1,
        size: Size = 50,
        sort: str | None = None,
    ):
        statuses = _selected(approval_status)
        choices("approval_status", statuses, APPROVAL_STATUSES)
        if valid_from_from and valid_from_to and valid_from_from > valid_from_to:
            raise invalid("valid_from_to", "開始より後の日を入れてください")
        criteria = ContractCriteria(
            institution_code=institution_code,
            product_code=product_code,
            valid_on=valid_on,
            valid_from_from=valid_from_from,
            valid_from_to=valid_from_to,
            statuses=statuses,
            entered_by=entered_by,
            sort=sort_keys(sort, CONTRACT_SORT_KEYS, ()),
        )
        rows, total = cases.contracts.search(criteria, scope=data_scope(request), page=page, size=size)
        return page_body(rows, page, size, total)

    @router.post(CONTRACTS, status_code=201)
    def register_contract(body: body_of.ContractRegister, request: Request):
        key = ContractKey(body.institution_code, body.product_code, body.valid_from)
        return cases.contracts.register(key, price=body.contract_price, valid_to=body.valid_to, **actor(request))

    @router.put(CONTRACT)
    def update_contract(
        institution_code: str, product_code: str, valid_from: dt.date, body: body_of.ContractUpdate, request: Request
    ):
        return cases.contracts.update(
            ContractKey(institution_code, product_code, valid_from),
            version=body.version,
            price=body.contract_price,
            valid_to=body.valid_to,
            **actor(request),
        )

    @router.post(CONTRACT + "/approve")
    def approve_contract(
        institution_code: str, product_code: str, valid_from: dt.date, body: schemas.VersionOnly, request: Request
    ):
        return cases.contracts.approve(
            ContractKey(institution_code, product_code, valid_from),
            version=body.version,
            scope=data_scope(request),
            **actor(request),
        )

    @router.post(CONTRACT + "/reject")
    def reject_contract(
        institution_code: str, product_code: str, valid_from: dt.date, body: body_of.ContractReject, request: Request
    ):
        return cases.contracts.reject(
            ContractKey(institution_code, product_code, valid_from),
            version=body.version,
            reason=body.reject_reason,
            scope=data_scope(request),
            **actor(request),
        )
