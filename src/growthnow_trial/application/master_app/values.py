"""マスタの区分の値を、外の層(web_api)へ渡す。値の置き場所は domain.master。"""

from ...domain.master.billing_party import BILLING_TYPES, GROUP
from ...domain.master.contract_price import APPROVAL_STATUSES
from ...domain.master.medical_institution import CLOSING_DAYS, INSTITUTION_TYPES, TRADE_STATUSES
from ...domain.master.product import SALES_STATUSES

__all__ = [
    "APPROVAL_STATUSES",
    "BILLING_TYPES",
    "CLOSING_DAYS",
    "GROUP",
    "INSTITUTION_TYPES",
    "SALES_STATUSES",
    "TRADE_STATUSES",
]
