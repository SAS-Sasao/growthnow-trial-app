"""マスタの処理(MD-19)。

名前ごとの置き場所は下の表。使うときに読むので、置き場所のファイルを足すだけで `application.master_app` から import できる。
"""

import importlib

_EXPORTS = {
    "MaintainMedicalInstitution": "institutions",
    "MaintainBillingParty": "billing_parties",
    "MaintainProduct": "products",
    "MaintainContractPrice": "contract_prices",
    "MaintainBusinessCalendar": "calendar",
    "RegisterInitialData": "initial_data",
    "MasterReader": "reader",
    "UnitPrice": "reader",
    "UnitPriceSource": "reader",
    "CenterCalendarSource": "reader",
}
__all__ = list(_EXPORTS)


def __getattr__(name: str):
    if name in _EXPORTS:
        return getattr(importlib.import_module(f".{_EXPORTS[name]}", __name__), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
