"""要求の本文の形(openapi): 商品・契約単価。"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AfterValidator, Field, StringConstraints

from ...application.master_app.values import SALES_STATUSES
from .schemas import BlankAsAbsent, Version, code_field, line_field

ProductKana = Annotated[str, StringConstraints(min_length=1, max_length=200, pattern=r"^[ァ-ヿ 　]+$")]
Gtin = Annotated[str, StringConstraints(min_length=1, max_length=14, pattern=r"^[0-9]+$")]

# 単価は 0.01 円以上・小数 2 桁まで。列は decimal(12,2)
Money = Annotated[Decimal, Field(ge=Decimal("0.01"), max_digits=12, decimal_places=2),
                  AfterValidator(lambda value: value.quantize(Decimal("0.01")))]


class ProductBody(BlankAsAbsent):
    """商品の項目。省かれた任意の項目は空にする。"""

    product_name: line_field(200)
    product_name_kana: ProductKana | None = None
    specification: line_field(200) | None = None
    maker_name: line_field(100) | None = None
    class_code: line_field(2)
    gtin: Gtin | None = None
    sales_unit: line_field(10)
    base_unit: line_field(10)
    units_per_sales_unit: Annotated[int, Field(ge=1, le=2_147_483_647)]
    lot_managed: bool
    serial_managed: bool
    expiry_managed: bool
    tax_code: line_field(4)
    sales_status: Literal[SALES_STATUSES]
    discontinued_on: dt.date | None = None


class ProductRegister(ProductBody):
    product_code: code_field(20)


class ProductUpdate(ProductBody):
    version: Version


class StandardPriceRegister(BlankAsAbsent):
    valid_from: dt.date
    valid_to: dt.date | None = None
    standard_price: Money


class ContractRegister(BlankAsAbsent):
    institution_code: line_field(10)
    product_code: line_field(20)
    valid_from: dt.date
    valid_to: dt.date | None = None
    contract_price: Money


class ContractUpdate(BlankAsAbsent):
    version: Version
    valid_to: dt.date | None = None
    contract_price: Money


class ContractReject(BlankAsAbsent):
    version: Version
    reject_reason: line_field(200)
