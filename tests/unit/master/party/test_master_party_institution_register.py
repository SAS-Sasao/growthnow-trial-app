"""医療機関の登録（MD-19 MaintainMedicalInstitution.register。API-040）。仕様: specs/unit/sales/FN-032.yaml。"""
from __future__ import annotations

from master_party_support import (BUSY, DUPLICATE, GROUP, INST, NOT_WRITTEN, ONE_ONLY, add_billing, assert_error,
                                  assert_status, group_billing, hold_billing, inst, inst_body, institutions)

FLAGS = ("invoice_mail_required", "lot_on_invoice", "consignment_enabled", "web_order_enabled", "edi_enabled")


def test_UT_681_同じ医療機関コードは登録できない(party):
    api = party.api("SALES_ADMIN")
    add_billing(party.db, "B000000030")
    before = institutions(party.db)
    r = api.post(INST, json=inst_body("H000000001", "B000000030", institution_name="架空総合病院 2"))
    assert_error(r, 409, "DUPLICATE_KEY", DUPLICATE)
    assert institutions(party.db) == before


def test_UT_682_無い請求先は登録できない(party):
    api = party.api("SALES_ADMIN")
    r = api.post(INST, json=inst_body("H000000050", "B999999999"))
    assert_error(r, 422, "MASTER_NOT_FOUND", "マスタに無いコードです")
    assert inst(party.db, "H000000050") is None


def test_UT_698_操作記録を書けないと医療機関も納品先も登録しない(party):
    api = party.api("SALES_ADMIN")
    add_billing(party.db, "B000000030")
    party.db.break_operation_log()
    r = api.post(INST, json=inst_body("H000000051", "B000000030"))
    assert_error(r, 500, "OPERATION_LOG_FAILED", NOT_WRITTEN)
    assert inst(party.db, "H000000051") is None
    assert party.db.count("delivery_destination", "institution_code = 'H000000051'") == 0


def test_UT_1323_請求先と締め日区分が違う医療機関は登録できない(party):
    group_billing(party.db, closing="月末")
    api = party.api("SALES_ADMIN")
    before = institutions(party.db)
    r = api.post(INST, json=inst_body("H000000052", "B000000010", closing_day_type="20日"))
    assert_error(r, 422, "CLOSING_GROUP_MISMATCH", GROUP)
    assert institutions(party.db) == before


def test_UT_1414_営業事務は1人で登録でき真偽の項目はいいえになる(party):
    group_billing(party.db, closing="月末")
    api = party.api("SALES_ADMIN")
    r = api.post(INST, json=inst_body("H000000053", "B000000010"))
    assert assert_status(r, 201)["version"] == 1
    row = inst(party.db, "H000000053")
    assert row["billing_code"] == "B000000010"
    assert row["closing_day_type"] == "月末"
    assert [row[k] for k in FLAGS] == [False] * len(FLAGS)


def test_UT_1415_医療機関ごとの請求先の1件目は選んだ締め日区分(party):
    add_billing(party.db, "B000000002")
    api = party.api("SALES_ADMIN")
    r = api.post(INST, json=inst_body("H000000054", "B000000002", closing_day_type="20日"))
    assert_status(r, 201)
    assert inst(party.db, "H000000054")["closing_day_type"] == "20日"


def test_UT_1416_医療機関ごとの請求先に2つ目は登録できない(party):
    api = party.api("SALES_ADMIN")
    before = institutions(party.db)
    r = api.post(INST, json=inst_body("H000000055", "B000000001"))
    assert_error(r, 422, "BILLING_TYPE_MISMATCH", ONE_ONLY)
    assert institutions(party.db) == before


def test_UT_1418_請求先の行を持たれていると混み合いを返す(party):
    group_billing(party.db)
    api = party.api("SALES_ADMIN")
    before = institutions(party.db)
    with hold_billing("B000000010", seconds=6):
        r = api.post(INST, json=inst_body("H000000056", "B000000010"))
    assert_error(r, 503, "LOCK_TIMEOUT", BUSY)
    assert institutions(party.db) == before


def test_UT_1529_締め日区分を送らないと請求先の値になる(party):
    group_billing(party.db, closing="20日")
    api = party.api("SALES_ADMIN")
    body = inst_body("H000000057", "B000000010")
    del body["closing_day_type"]
    assert_status(api.post(INST, json=body), 201)
    assert inst(party.db, "H000000057")["closing_day_type"] == "20日"


def test_UT_1530_請求先と同じ締め日区分を送ると登録する(party):
    group_billing(party.db, closing="20日")
    api = party.api("SALES_ADMIN")
    r = api.post(INST, json=inst_body("H000000058", "B000000010", closing_day_type="20日"))
    assert_status(r, 201)
    assert inst(party.db, "H000000058")["closing_day_type"] == "20日"
