"""医療機関の担当者は社内向けの医療機関の照会（API-039）を呼べない。仕様: specs/unit/sales/FN-033.yaml（UT-699。DC-199）。"""
from __future__ import annotations

from master_party_support import INST, assert_error, inst


def test_UT_699_医療機関の担当者は社内向けの医療機関の照会を呼べない(party):
    user = party.env.add_user("hosp01", ["HOSPITAL_ORDER"], user_id="hosp01", institution="H000000001")
    api = party.env.login(user)
    before = inst(party.db)
    response = api.get(f"{INST}/H000000001")
    assert_error(response, 401, "UNAUTHENTICATED")
    assert "institution_name" not in response.text
    assert party.db.logs(result="拒否") == []
    assert inst(party.db) == before
