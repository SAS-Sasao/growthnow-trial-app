"""組み立て: 商品・契約単価。"""
from __future__ import annotations

from dataclasses import dataclass

from ...application.master_app.contract_prices import MaintainContractPrice
from ...application.master_app.products import MaintainProduct
from ...application.master_app.unit_price import UnitPriceLookup
from ..persistence.master_price import SqlContractPriceRepository, SqlProductRepository
from .shared import Shared


@dataclass(frozen=True)
class PriceCases:
    """ルータに渡すユースケースと、MasterReader の単価の実装。"""

    products: MaintainProduct
    contracts: MaintainContractPrice
    price_reader: UnitPriceLookup


def compose(shared: Shared) -> PriceCases:
    uow_factory = shared.uow_factory(products=SqlProductRepository, contracts=SqlContractPriceRepository)
    return PriceCases(products=MaintainProduct(uow_factory, shared.clock),
                      contracts=MaintainContractPrice(uow_factory, shared.clock),
                      price_reader=UnitPriceLookup(uow_factory))
