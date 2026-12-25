"""請求先（API-048〜051。MD-19 MaintainBillingParty）。仕様: specs/unit/sales/FN-047.yaml。"""
from __future__ import annotations

from master_party_support import (BILL, BUSY, DUPLICATE, NOT_WRITTEN, ONE_ONLY, STALE, add_billing, assert_error,
                                  assert_status, bill, bill_body, bill_change, body_text, group_billing,
                                  hold_billing, inst, institutions)

INVALID = "入力に誤りがあります。印の付いた欄を直してください"
MEMBERS = ("H000000001", "H000000003")


def _exists(db, code):
    return db.count("billing_party", "billing_code = %s", [code])


def _group(party):
    """法人一括 B000000010（月末・版 2）と属する医療機関 2 件（月末・版 4）。"""
    group_billing(party.db, members=MEMBERS, version=2, member_version=4)


def _members(db):
    return [(inst(db, c)["closing_day_type"], inst(db, c)["version"]) for c in MEMBERS]


def test_UT_837_同じ請求先コードは登録できない(party):
    api = party.api("ACCOUNTING")
    r = api.post(BILL, json=bill_body("B000000001"))
    assert_error(r, 409, "DUPLICATE_KEY", DUPLICATE)
    assert _exists(party.db, "B000000001") == 1
    assert bill(party.db)["billing_name"] == "架空請求先"


def test_UT_838_古い版で宛名部署を直すと衝突(party):
    party.db.execute("UPDATE billing_party SET version = 3, attention = '総務課' WHERE billing_code = 'B000000001'")
    api = party.api("ACCOUNTING")
    r = api.put(f"{BILL}/B000000001", json=bill_change(party.db, attention="経理課", version=2))
    assert_error(r, 409, "VERSION_CONFLICT", STALE)
    row = bill(party.db)
    assert (row["attention"], row["version"]) == ("総務課", 3)


def test_UT_839_形の違うメールアドレスは登録しない(party):
    api = party.api("ACCOUNTING")
    r = api.post(BILL, json=bill_body("B000000060", invoice_email="keiri@"))
    assert_error(r, 400, "VALIDATION_ERROR", INVALID)
    assert _exists(party.db, "B000000060") == 0


def test_UT_840_11桁の請求先コードは登録しない(party):
    api = party.api("ACCOUNTING")
    before = party.db.count("billing_party")
    r = api.post(BILL, json=bill_body("B0000000601"))
    assert_error(r, 400, "VALIDATION_ERROR")
    assert party.db.count("billing_party") == before


def test_UT_841_10桁の請求先コードは版1で登録する(party):
    api = party.api("ACCOUNTING")
    r = api.post(BILL, json=bill_body("B000000061", billing_name="架空医療法人", billing_type="法人一括",
                                      invoice_email="keiri@example.invalid", postal_code="000-0000",
                                      closing_day_type="月末"))
    assert assert_status(r, 201) == {"billing_code": "B000000061", "version": 1}
    row = bill(party.db, "B000000061")
    assert (row["billing_name"], row["billing_type"], row["invoice_email"], row["postal_code"],
            row["closing_day_type"], row["version"]) == (
        "架空医療法人", "法人一括", "keiri@example.invalid", "000-0000", "月末", 1)


def test_UT_843_営業事務は請求先を登録できない(party):
    api = party.api("SALES_ADMIN")
    r = api.post(BILL, json=bill_body("B000000062"))
    assert_error(r, 403, "FORBIDDEN")
    assert _exists(party.db, "B000000062") == 0


def test_UT_971_操作記録を書けないと請求先は登録しない(party):
    api = party.api("ACCOUNTING")
    party.db.break_operation_log()
    r = api.post(BILL, json=bill_body("B000000071", attention="経理課"))
    assert_error(r, 500, "OPERATION_LOG_FAILED", NOT_WRITTEN)
    assert _exists(party.db, "B000000071") == 0


def test_UT_972_操作記録を書けないと宛名部署は変わらない(party):
    party.db.execute("UPDATE billing_party SET version = 3, attention = '経理課' WHERE billing_code = 'B000000001'")
    api = party.api("ACCOUNTING")
    party.db.break_operation_log()
    r = api.put(f"{BILL}/B000000001", json=bill_change(party.db, attention="財務課"))
    assert_error(r, 500, "OPERATION_LOG_FAILED")
    row = bill(party.db)
    assert (row["attention"], row["version"]) == ("経理課", 3)


def test_UT_1333_一覧が1000件を超えると返さない(party):
    party.db.execute(
        "INSERT INTO billing_party (billing_code, billing_name, billing_type, postal_code, address, created_by, "
        "created_program, updated_by, updated_program) "
        "SELECT 'M' || lpad(n::text, 9, '0'), '架空請求先 ' || n, '医療機関ごと', '000-0000', '架空県架空市1', "
        "'BATCH', 'TEST', 'BATCH', 'TEST' FROM generate_series(1, 1001 - "
        "(SELECT count(*)::int FROM billing_party WHERE billing_name LIKE '%%架空%%')) AS n", [])
    assert party.db.count("billing_party", "billing_name LIKE %s", ["%架空%"]) == 1001
    api = party.api("ACCOUNTING")
    r = api.get(BILL, params={"keyword": "架空"})
    assert_error(r, 422, "RESULT_LIMIT_OVER", "条件に合う請求先が 1,000 件を超えました。条件を絞ってください")
    assert "items" not in r.json()


def test_UT_1334_締め日区分を変えると属する医療機関もそろう(party):
    _group(party)
    api = party.api("ACCOUNTING")
    mark = party.log_mark()
    r = api.put(f"{BILL}/B000000010", json=bill_change(party.db, "B000000010", closing_day_type="20日", version=2))
    body = assert_status(r, 200)
    assert sorted((m["institution_code"], m["closing_day_type"], m["version"])
                  for m in body["changed_institutions"]) == [(c, "20日", 5) for c in MEMBERS]
    assert _members(party.db) == [("20日", 5)] * 2
    row = bill(party.db, "B000000010")
    assert (row["closing_day_type"], row["version"]) == ("20日", 3)
    assert len(party.new_logs(mark)) == 1


def test_UT_1335_請求先の行を持たれていると医療機関も変えない(party):
    _group(party)
    api = party.api("ACCOUNTING")
    body = bill_change(party.db, "B000000010", closing_day_type="20日")
    with hold_billing("B000000010", seconds=6):
        r = api.put(f"{BILL}/B000000010", json=body)
    assert_error(r, 503, "LOCK_TIMEOUT", BUSY)
    assert _members(party.db) == [("月末", 4)] * 2


def test_UT_1336_医療機関ごとの請求先に締め日区分は入れない(party):
    api = party.api("ACCOUNTING")
    before = (bill(party.db), institutions(party.db))
    r = api.put(f"{BILL}/B000000001", json=bill_change(party.db, closing_day_type="20日"))
    assert_error(r, 400, "VALIDATION_ERROR")
    assert (bill(party.db), institutions(party.db)) == before


def test_UT_1423_医療機関が2つある請求先は医療機関ごとに戻せない(party):
    _group(party)
    api = party.api("ACCOUNTING")
    body = bill_change(party.db, "B000000010", billing_type="医療機関ごと")
    del body["closing_day_type"]
    r = api.put(f"{BILL}/B000000010", json=body)
    assert_error(r, 422, "BILLING_TYPE_MISMATCH", ONE_ONLY)
    assert bill(party.db, "B000000010")["billing_type"] == "法人一括"


def test_UT_1424_郵便番号が空か形が違うと登録しない(party):
    api = party.api("ACCOUNTING")
    for postal_code in ("", "abc"):
        r = api.post(BILL, json=bill_body("B000000063", postal_code=postal_code))
        assert_error(r, 400, "VALIDATION_ERROR")
        assert _exists(party.db, "B000000063") == 0, postal_code


def _with_contacts(party):
    party.db.execute(
        "UPDATE billing_party SET address = '架空県架空市請求町1', phone_no = '00-0000-0003', "
        "invoice_email = 'seikyu@example.invalid', payer_name_kana = 'カクウセイキュウ' "
        "WHERE billing_code = 'B000000001'")


def test_UT_1471_照会は連絡先と振込名義カナを返し参照を記録する(party):
    _with_contacts(party)
    api = party.api("ACCOUNTING")
    mark = party.log_mark()
    body = assert_status(api.get(f"{BILL}/B000000001"), 200)
    assert (body["address"], body["phone_no"], body["invoice_email"], body["payer_name_kana"]) == (
        "架空県架空市請求町1", "00-0000-0003", "seikyu@example.invalid", "カクウセイキュウ")
    assert [x["operation_type"] for x in party.new_logs(mark)] == ["参照"]


def test_UT_1472_参照の記録を書けないと住所を返さない(party):
    _with_contacts(party)
    api = party.api("ACCOUNTING")
    party.db.break_operation_log()
    r = api.get(f"{BILL}/B000000001")
    assert_error(r, 500, "OPERATION_LOG_FAILED")
    for secret in ("架空県架空市請求町1", "00-0000-0003", "seikyu@example.invalid", "カクウセイキュウ"):
        assert secret not in body_text(r)


def test_UT_1532_法人一括は締め日区分が無いと登録しない(party):
    api = party.api("ACCOUNTING")
    body = bill_body("B000000064", billing_type="法人一括")
    del body["closing_day_type"]
    assert_error(api.post(BILL, json=body), 400, "VALIDATION_ERROR")
    assert _exists(party.db, "B000000064") == 0


def test_UT_1533_医療機関ごとに締め日区分を入れると登録しない(party):
    api = party.api("ACCOUNTING")
    r = api.post(BILL, json=bill_body("B000000065", billing_type="医療機関ごと", closing_day_type="月末"))
    assert_error(r, 400, "VALIDATION_ERROR")
    assert _exists(party.db, "B000000065") == 0


def test_UT_1534_締め日区分なしで法人一括に変えない(party):
    party.db.execute("UPDATE billing_party SET version = 2 WHERE billing_code = 'B000000001'")
    api = party.api("ACCOUNTING")
    body = bill_change(party.db, billing_type="法人一括")
    assert "closing_day_type" not in body
    assert_error(api.put(f"{BILL}/B000000001", json=body), 400, "VALIDATION_ERROR")
    row = bill(party.db)
    assert (row["billing_type"], row["version"]) == ("医療機関ごと", 2)


def test_UT_1535_検索は振込名義カナを返し参照を記録する(party):
    _with_contacts(party)
    add_billing(party.db, "B000000004", "架空医療法人", "法人一括", "月末", payer_name_kana="カクウイリョウホウジン")
    api = party.api("SALES_ADMIN")
    mark = party.log_mark()
    body = assert_status(api.get(BILL, params={"keyword": "架空"}), 200)
    assert sorted((i["billing_code"], i["payer_name_kana"]) for i in body["items"]) == [
        ("B000000001", "カクウセイキュウ"), ("B000000004", "カクウイリョウホウジン")]
    assert [x["operation_type"] for x in party.new_logs(mark)] == ["参照"]


def test_UT_1536_参照の記録を書けないと一覧を返さない(party):
    _with_contacts(party)
    api = party.api("SALES_ADMIN")
    party.db.break_operation_log()
    r = api.get(BILL, params={"keyword": "架空"})
    assert_error(r, 500, "OPERATION_LOG_FAILED")
    assert "items" not in r.json()
    assert "カクウセイキュウ" not in body_text(r)
