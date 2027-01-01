"""請求先照会（API-049。MD-19 MaintainBillingParty.get）。仕様: specs/unit/sales/FN-047.yaml の UT-1640（DC-208）。"""
from __future__ import annotations

from master_party_support import BILL, add_billing, add_inst, assert_status


def test_UT_1640_結び付いた医療機関に締め日区分を添える(party):
    add_billing(party.db, "B000000025", "架空法人一括", billing_type="法人一括", closing="25日")
    add_inst(party.db, "H000000021", "架空第一病院", billing="B000000025", closing_day_type="25日")
    add_inst(party.db, "H000000022", "架空第二病院", billing="B000000025", closing_day_type="25日")
    body = assert_status(party.api("ACCOUNTING").get(f"{BILL}/B000000025"))
    assert body["institutions"] == [
        {"institution_code": "H000000021", "institution_name": "架空第一病院", "closing_day_type": "25日"},
        {"institution_code": "H000000022", "institution_name": "架空第二病院", "closing_day_type": "25日"}]
