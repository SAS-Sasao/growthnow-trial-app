"""要求の本文の形(openapi): 商品・契約単価。"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AfterValidator, Field

from .schemas import BlankAsAbsent, Version, text_field

# 単価は 0.01 円以上・小数 2 桁まで。列は decimal(12,2)
Money = Annotated[Decimal, Field(ge=Decimal("0.01"), max_digits=12, decimal_places=2),
                  AfterValidator(lambda value: value.quantize(Decimal("0.01")))]


class ProductBody(BlankAsAbsent):
    """商品の項目。省かれた任意の項目は空にする。"""

    product_name: text_field(200)
    product_name_kana: text_field(200) | None = None
    specification: text_field(200) | None = None
    maker_name: text_field(100) | None = None
    class_code: text_field(2)
    gtin: text_field(14) | None = None
    sales_unit: text_field(10)
    base_unit: text_field(10)
    units_per_sales_unit: Annotated[int, Field(ge=1, le=2_147_483_647)]
    lot_managed: bool
    serial_managed: bool
    expiry_managed: bool
    tax_code: text_field(4)
    sales_status: Literal["販売中", "販売終了"]
    discontinued_on: dt.date | None = None


class ProductRegister(ProductBody):
    product_code: text_field(20)


class ProductUpdate(ProductBody):
    version: Version


class StandardPriceRegister(BlankAsAbsent):
    valid_from: dt.date
    valid_to: dt.date | None = None
    standard_price: Money


class ContractRegister(BlankAsAbsent):
    institution_code: text_field(10)
    product_code: text_field(20)
    valid_from: dt.date
    valid_to: dt.date | None = None
    contract_price: Money


class ContractUpdate(BlankAsAbsent):
    version: Version
    valid_to: dt.date | None = None
    contract_price: Money


class ContractReject(BlankAsAbsent):
    version: Version
    reject_reason: text_field(200)
