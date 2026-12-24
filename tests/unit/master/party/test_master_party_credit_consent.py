"""与信限度の設定（API-046）と短期限品了承（MD-14。API-047）。仕様: specs/unit/sales/FN-016・032.yaml。"""
from __future__ import annotations

from master_party_support import (FORBIDDEN, INST, NOT_WRITTEN, STALE, TODAY, add_consent, add_credit, add_inst,
                                  assert_error, assert_status, consent_body, consents, credit, day, inst)

CREDIT = f"{INST}/H000000001/credit-limit"
CONSENT = f"{INST}/H000000001/short-expiry-consent"
CONSENT_10 = f"{INST}/1000000001/short-expiry-consent"


def _credit_state(db, billing="B000000001"):
    row = credit(db, billing)
    return (int(row["credit_limit"]), row["version"])


def _hospital(party):
    add_inst(party.db, "1000000001", "架空総合病院")
    return inst(party.db, "1000000001")


def _consent_state(db, institution="H000000001"):
    return [(r["consent_status"], r["version"]) for r in consents(db, institution)]


def test_UT_692_古い版で与信限度額を設定すると衝突(party):
    add_credit(party.db, limit=3000000, version=7)
    api = party.api("ACCOUNTING")
    r = api.put(CREDIT, json={"version": 6, "credit_limit": 5000000})
    assert_error(r, 409, "VERSION_CONFLICT", STALE)
    assert _credit_state(party.db) == (3000000, 7)


def test_UT_694_マイナスの与信限度額は入れない(party):
    add_credit(party.db, limit=3000000, version=1)
    api = party.api("ACCOUNTING")
    r = api.put(CREDIT, json={"version": 1, "credit_limit": -1})
    assert_error(r, 400, "VALIDATION_ERROR", "入力に誤りがあります。印の付いた欄を直してください")
    assert _credit_state(party.db) == (3000000, 1)


def test_UT_695_与信限度額0を設定し設定日と設定者を入れる(party):
    add_credit(party.db, limit=3000000, version=1)
    api = party.api("ACCOUNTING", "U0004")
    version = inst(party.db)["version"]
    body = assert_status(api.put(CREDIT, json={"version": 1, "credit_limit": 0}), 200)
    assert (body["credit_limit"], body["version"], body["billing_code"]) == (0, 2, "B000000001")
    row = credit(party.db)
    assert (int(row["credit_limit"]), row["version"], row["set_on"], row["set_by"]) == (0, 2, TODAY, "U0004")
    assert inst(party.db)["version"] == version


def test_UT_949_操作記録を書けないと与信限度額は変わらない(party):
    add_credit(party.db, limit=5000000, version=5)
    api = party.api("ACCOUNTING")
    party.db.break_operation_log()
    r = api.put(CREDIT, json={"version": 5, "credit_limit": 6000000})
    assert_error(r, 500, "OPERATION_LOG_FAILED")
    assert _credit_state(party.db) == (5000000, 5)


def _credit_1000000001(party, limit=5000000):
    before = _hospital(party)
    billing = before["billing_code"]
    add_credit(party.db, billing, limit=limit, version=3)
    return before, billing


def test_UT_219_与信限度額0を保存し医療機関の版は変えない(party):
    before, billing = _credit_1000000001(party)
    api = party.api("ACCOUNTING")
    r = api.put(f"{INST}/1000000001/credit-limit", json={"version": 3, "credit_limit": 0})
    assert assert_status(r, 200)["version"] == 4
    assert _credit_state(party.db, billing) == (0, 4)
    assert inst(party.db, "1000000001")["version"] == before["version"]


def test_UT_220_与信限度額マイナス1は保存しない(party):
    _, billing = _credit_1000000001(party)
    api = party.api("ACCOUNTING")
    r = api.put(f"{INST}/1000000001/credit-limit", json={"version": 3, "credit_limit": -1})
    assert_error(r, 400, "VALIDATION_ERROR")
    assert _credit_state(party.db, billing) == (5000000, 3)


def test_UT_693_古い版で了承を取り下げると衝突(party):
    add_consent(party.db, version=3)
    api = party.api("SALES_ADMIN")
    r = api.put(CONSENT, json=consent_body("取り下げ", version=2))
    assert_error(r, 409, "VERSION_CONFLICT", STALE)
    assert _consent_state(party.db) == [("了承", 3)]


def test_UT_1468_無い医療機関の了承は登録しない(party):
    api = party.api("SALES_ADMIN")
    r = api.put(f"{INST}/H999999999/short-expiry-consent", json=consent_body())
    assert_error(r, 422, "MASTER_NOT_FOUND", "マスタに無いコードです")
    assert party.db.count("short_expiry_consent") == 0


def test_UT_209_了承を登録し医療機関の版は変えない(party):
    before = _hospital(party)
    api = party.api("SALES_ADMIN")
    mark = party.log_mark()
    r = api.put(CONSENT_10, json=consent_body("了承", "2027-04-01", "薬剤部長"))
    assert assert_status(r, 200) == {"consent_status": "了承", "version": 1}
    rows = consents(party.db, "1000000001")
    assert len(rows) == 1
    row = rows[0]
    assert (row["consent_status"], row["consented_on"], row["consenter_title"], row["registered_by"],
            row["version"]) == ("了承", day("2027-04-01"), "薬剤部長", "jimu01", 1)
    assert inst(party.db, "1000000001")["version"] == before["version"]
    assert len(party.new_logs(mark)) == 1


def test_UT_210_了承日の無い了承は登録しない(party):
    _hospital(party)
    api = party.api("SALES_ADMIN")
    body = consent_body()
    del body["consented_on"]
    r = api.put(CONSENT_10, json=body)
    assert_error(r, 400, "VALIDATION_ERROR")
    assert consents(party.db, "1000000001") == []


def test_UT_211_マスタに無い医療機関の了承は作らない(party):
    api = party.api("SALES_ADMIN")
    r = api.put(f"{INST}/1000000099/short-expiry-consent", json=consent_body())
    assert_error(r, 422, "MASTER_NOT_FOUND")
    assert party.db.count("short_expiry_consent") == 0


def test_UT_212_古い版の取り下げは衝突し了承のまま(party):
    _hospital(party)
    add_consent(party.db, "1000000001", version=2)
    api = party.api("SALES_ADMIN")
    r = api.put(CONSENT_10, json=consent_body("取り下げ", version=1))
    assert_error(r, 409, "VERSION_CONFLICT")
    assert _consent_state(party.db, "1000000001") == [("了承", 2)]


def test_UT_213_2回目の登録は行を直して1行のまま(party):
    _hospital(party)
    add_consent(party.db, "1000000001", version=1)
    api = party.api("SALES_ADMIN")
    r = api.put(CONSENT_10, json=consent_body("了承", "2027-04-02", version=1))
    assert_status(r, 200)
    rows = consents(party.db, "1000000001")
    assert [(x["consented_on"], x["version"]) for x in rows] == [(day("2027-04-02"), 2)]


def test_UT_214_操作記録でDBのエラーが出たら了承は残らない(party):
    _hospital(party)
    api = party.api("SALES_ADMIN")
    party.db.break_operation_log()
    r = api.put(CONSENT_10, json=consent_body())
    assert r.status_code == 500, r.text
    assert consents(party.db, "1000000001") == []


def test_UT_215_営業は了承を登録できない(party):
    _hospital(party)
    api = party.api("SALES")
    r = api.put(CONSENT_10, json=consent_body())
    assert_error(r, 403, "FORBIDDEN", FORBIDDEN)
    assert consents(party.db, "1000000001") == []


def test_UT_896_操作記録を書けないと了承を取り消してメッセージを返す(party):
    _hospital(party)
    api = party.api("SALES_ADMIN")
    party.db.break_operation_log()
    r = api.put(CONSENT_10, json=consent_body())
    assert_error(r, 500, "OPERATION_LOG_FAILED", NOT_WRITTEN)
    assert consents(party.db, "1000000001") == []
