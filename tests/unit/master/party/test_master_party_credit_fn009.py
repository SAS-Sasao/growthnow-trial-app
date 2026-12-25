"""与信限度の設定を、マスタの機能（FN-032）の分として確かめる（API-046）。仕様: specs/unit/sales/FN-009.yaml（UT-132。DC-199）。"""
from __future__ import annotations

from master_party_support import INST, STALE, add_credit, add_inst, assert_error, credit, inst

CODE = "1000000001"


def test_UT_132_古い版で与信限度額を変えると衝突し医療機関の版は使わない(party):
    add_inst(party.db, CODE, "架空総合病院")
    before = inst(party.db, CODE)
    billing = before["billing_code"]
    add_credit(party.db, billing, limit=5000000, version=5)
    api = party.api("ACCOUNTING")
    response = api.put(f"{INST}/{CODE}/credit-limit", json={"version": 4, "credit_limit": 6000000})
    assert_error(response, 409, "VERSION_CONFLICT", STALE)
    row = credit(party.db, billing)
    assert (int(row["credit_limit"]), row["version"]) == (5000000, 5)
    assert inst(party.db, CODE)["version"] == before["version"]
