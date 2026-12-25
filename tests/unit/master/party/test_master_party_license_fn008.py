"""販売許可の登録と変更を、マスタの機能（FN-032）の分として確かめる（API-044・045）。仕様: specs/unit/sales/FN-008.yaml（UT-112〜114。DC-199）。

仕様の医療機関 1000000001 と販売許可 L-01 は、この試験の許可種別 L01 で置く。
"""
from __future__ import annotations

from master_party_support import (DUPLICATE, INST, STALE, add_inst, add_license, assert_error, day, license_body,
                                  license_change_body, license_path, licenses)

CODE = "1000000001"


def _state(db, institution=CODE):
    return [(r["valid_from"], r["valid_to"], r["version"]) for r in licenses(db, institution)]


def test_UT_112_同じ組の販売許可は二重に登録しない(party):
    add_inst(party.db, CODE, "架空総合病院")
    add_license(party.db, CODE, valid_from="2026-04-01", valid_to="2032-03-31")
    api = party.api("QA_REGULATORY")
    response = api.post(f"{INST}/{CODE}/licenses", json=license_body(valid_from="2026-04-01"))
    assert_error(response, 409, "DUPLICATE_KEY", DUPLICATE)
    assert len(licenses(party.db, CODE)) == 1


def test_UT_113_マスタに無い医療機関の販売許可は作らない(party):
    api = party.api("QA_REGULATORY")
    response = api.post(f"{INST}/1000000099/licenses", json=license_body(valid_from="2027-04-01"))
    assert_error(response, 422, "MASTER_NOT_FOUND")
    assert party.db.count("sales_license") == 0


def test_UT_114_古い版で販売許可の有効期限を直すと衝突(party):
    add_inst(party.db, CODE, "架空総合病院")
    add_license(party.db, CODE, valid_from="2026-04-01", valid_to="2032-03-31", version=2)
    api = party.api("QA_REGULATORY")
    response = api.put(license_path(CODE, "2026-04-01"), json=license_change_body(1, "2033-03-31"))
    assert_error(response, 409, "VERSION_CONFLICT", STALE)
    assert _state(party.db) == [(day("2026-04-01"), day("2032-03-31"), 2)]
