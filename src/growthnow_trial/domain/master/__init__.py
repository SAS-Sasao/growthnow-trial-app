"""マスタの決まり(MD-07)。

名前ごとの置き場所は下の表。使うときに読むので、置き場所のファイルを足すだけで `domain.master` から import できる。
"""
import importlib

from .validity_period import OPEN_END, ValidityPeriod

_EXPORTS = {
    "MedicalInstitution": "medical_institution", "BillingParty": "billing_party",
    "Product": "product", "StandardPrice": "standard_price", "ContractPrice": "contract_price",
    "BusinessCalendar": "business_calendar", "TaxType": "tax_type",
}
__all__ = ["OPEN_END", "ValidityPeriod", *_EXPORTS]


def __getattr__(name: str):
    if name in _EXPORTS:
        return getattr(importlib.import_module(f".{_EXPORTS[name]}", __name__), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
