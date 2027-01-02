"""商品・単価の処理が使う口(実装は adapter.persistence.master_price)。"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from ..audit_app.record import AuditUnitOfWork
from ..common import Actor


# 検索で並べ替えられる項目
PRODUCT_SORT_KEYS = (
    "product_code",
    "product_name",
    "specification",
    "maker_name",
    "class_code",
    "gtin",
    "sales_unit",
    "units_per_sales_unit",
    "sales_status",
    "standard_price",
)
CONTRACT_SORT_KEYS = (
    "institution_code",
    "product_code",
    "valid_from",
    "valid_to",
    "contract_price",
    "approval_status",
    "entered_by",
    "institution_name",
    "product_name",
    "standard_price",
)


@dataclass(frozen=True)
class ProductCriteria:
    product_code: str | None = None
    keyword: str | None = None
    maker_name: str | None = None
    gtin: str | None = None
    class_codes: tuple[str, ...] = ()
    sales_status: str | None = None
    sort: tuple[tuple[str, bool], ...] = ()


@dataclass(frozen=True)
class ContractCriteria:
    institution_code: str | None = None
    product_code: str | None = None
    valid_on: dt.date | None = None
    valid_from_from: dt.date | None = None
    valid_from_to: dt.date | None = None
    statuses: tuple[str, ...] = ()
    entered_by: str | None = None
    sort: tuple[tuple[str, bool], ...] = ()


@dataclass(frozen=True)
class ContractKey:
    institution_code: str
    product_code: str
    valid_from: dt.date


class ProductRepository(Protocol):
    def get(self, product_code: str) -> dict | None: ...

    def lock(self, product_code: str) -> dict | None:
        """商品の行を取る(5 秒で LockTimeout)。"""

    def class_rank(self, class_code: str) -> int | None: ...

    def has_tax(self, tax_code: str, on: dt.date) -> bool: ...

    def insert(self, values: dict, actor: Actor) -> None: ...

    def update(self, product_code: str, values: dict, actor: Actor, *, expected_version: int) -> int: ...

    def ensure_lotless_row(self, product_code: str, actor: Actor) -> None: ...

    def class_count(self) -> int:
        """医療機器分類の値の数。"""

    def count(self, criteria: ProductCriteria) -> int: ...

    def search(self, criteria: ProductCriteria, *, today: dt.date, limit: int, offset: int) -> list[dict]: ...

    def standard_prices(self, product_code: str) -> list[dict]: ...

    def standard_price_on(self, product_code: str, on: dt.date) -> Decimal | None: ...

    def insert_standard_price(self, values: dict, actor: Actor) -> None: ...

    def close_standard_price(self, product_code: str, valid_from: dt.date, valid_to: dt.date, actor: Actor) -> None: ...


class ContractPriceRepository(Protocol):
    def institution_exists(self, institution_code: str) -> bool: ...

    def lock(self, key: ContractKey) -> dict | None: ...

    def lock_pair(self, institution_code: str, product_code: str) -> list[dict]:
        """医療機関 × 商品の全部の版を、適用開始日の順に取る。"""

    def insert(self, values: dict, actor: Actor) -> None: ...

    def update(self, key: ContractKey, values: dict, actor: Actor) -> int: ...

    def approved_price_on(self, institution_code: str, product_code: str, on: dt.date) -> Decimal | None: ...

    def count(self, criteria: ContractCriteria, *, scope: frozenset[str] | None) -> int: ...

    def search(
        self, criteria: ContractCriteria, *, scope: frozenset[str] | None, price_on: dt.date, limit: int, offset: int
    ) -> list[dict]: ...


class PriceUnitOfWork(AuditUnitOfWork, Protocol):
    products: ProductRepository
    contracts: ContractPriceRepository

    def __enter__(self) -> "PriceUnitOfWork": ...


PriceUnitOfWorkFactory = Callable[[], PriceUnitOfWork]
