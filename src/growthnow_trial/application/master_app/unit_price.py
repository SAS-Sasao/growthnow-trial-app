"""受注に当たる単価を読む(RL-01)。"""

from __future__ import annotations

import datetime as dt

from ...domain.master.contract_price import choose_unit_price
from .price_ports import PriceUnitOfWorkFactory
from .reader import UnitPrice


class UnitPriceLookup:
    def __init__(self, uow_factory: PriceUnitOfWorkFactory):
        self.uow_factory = uow_factory

    def unit_price(self, institution_code: str, product_code: str, on: dt.date) -> UnitPrice:
        with self.uow_factory() as uow:
            contract = uow.contracts.approved_price_on(institution_code, product_code, on)
            standard = uow.products.standard_price_on(product_code, on)
        return UnitPrice(*choose_unit_price(contract, standard))
