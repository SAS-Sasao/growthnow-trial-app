"""請求先の変更の行の取り方（API-051。MD-19 MaintainBillingParty.change）。仕様: specs/unit/sales/FN-047.yaml の UT-1673。"""
from __future__ import annotations

from master_party_support import BILL, BUSY, assert_error, bill, bill_change, hold_billing


def test_UT_1673_締めが請求先の行を持っている間の変更は混み合いで断る(party):
    party.db.execute("UPDATE billing_party SET version = 3, attention = '経理課' WHERE billing_code = 'B000000001'")
    api = party.api("ACCOUNTING")
    body = bill_change(party.db, attention="財務課", version=3)
    with hold_billing("B000000001"):
        response = api.put(f"{BILL}/B000000001", json=body)
    assert_error(response, 503, "LOCK_TIMEOUT", BUSY)
    row = bill(party.db)
    assert (row["attention"], row["version"]) == ("経理課", 3)
