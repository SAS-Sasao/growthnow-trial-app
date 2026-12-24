"""医療機関の変更（API-041）・検索（API-038）・照会（API-039）。仕様: specs/unit/sales/FN-032・033・047.yaml。"""
from __future__ import annotations

import os
import threading
import time

from master_party_support import (BUSY, DUPLICATE, FORBIDDEN, GROUP, INST, NOT_WRITTEN, ONE_ONLY, STALE, add_billing,
                                  add_dest, add_inst, assert_error, assert_status, body_text, group_billing,
                                  hold_institution, inst, inst_change, institutions, set_inst)

URL = f"{INST}/H000000001"


def test_UT_683_無い担当営業所には変えられない(party):
    set_inst(party.db, "H000000001", version=3)
    api = party.api("SALES_ADMIN")
    r = api.put(URL, json=inst_change(party.db, office_code="S99"))
    assert_error(r, 422, "MASTER_NOT_FOUND")
    row = inst(party.db)
    assert (row["office_code"], row["version"]) == ("S01", 3)


def test_UT_684_古い版で締め日区分を直すと衝突(party):
    set_inst(party.db, "H000000001", version=4)
    api = party.api("ACCOUNTING")
    r = api.put(URL, json=inst_change(party.db, closing_day_type="20日", version=3))
    assert_error(r, 409, "VERSION_CONFLICT", STALE)
    row = inst(party.db)
    assert (row["closing_day_type"], row["version"]) == ("月末", 4)


def test_UT_944_操作記録を書けないと担当営業所は変わらない(party):
    set_inst(party.db, "H000000001", version=3)
    api = party.api("SALES_ADMIN")
    party.db.break_operation_log()
    r = api.put(URL, json=inst_change(party.db, office_code="S02"))
    assert_error(r, 500, "OPERATION_LOG_FAILED", NOT_WRITTEN)
    row = inst(party.db)
    assert (row["office_code"], row["version"]) == ("S01", 3)


def test_UT_1324_法人一括の下の締め日区分だけは変えられない(party):
    group_billing(party.db, members=("H000000001", "H000000003"))
    api = party.api("ACCOUNTING")
    before = institutions(party.db)
    r = api.put(f"{INST}/H000000003", json=inst_change(party.db, "H000000003", closing_day_type="20日"))
    assert_error(r, 422, "CLOSING_GROUP_MISMATCH", GROUP)
    assert institutions(party.db) == before


def test_UT_1417_医療機関ごとの請求先に2つ目は結び付けられない(party):
    api = party.api("ACCOUNTING")
    before = inst(party.db, "H000000002")
    r = api.put(f"{INST}/H000000002", json=inst_change(party.db, "H000000002", billing_code="B000000001"))
    assert_error(r, 422, "BILLING_TYPE_MISMATCH", ONE_ONLY)
    assert inst(party.db, "H000000002") == before


def test_UT_1419_請求先の行の後に医療機関の行を取り取れなければ混み合い(party):
    import psycopg

    api = party.api("ACCOUNTING")
    body = inst_change(party.db, closing_day_type="20日")
    result = {}
    billing_locked = False
    with hold_institution(seconds=6):
        worker = threading.Thread(target=lambda: result.update(r=api.put(URL, json=body)))
        worker.start()
        # 要求がロックを待ち始めたら、請求先の行がもう取られている（請求先 → 医療機関の順）かを見る
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline and worker.is_alive():
            if party.db.scalar("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() "
                               "AND wait_event_type = 'Lock'"):
                with psycopg.connect(dbname=os.environ["PGDATABASE"]) as other:
                    try:
                        other.execute("SELECT 1 FROM billing_party WHERE billing_code = 'B000000001' "
                                      "FOR UPDATE NOWAIT")
                    except psycopg.errors.LockNotAvailable:
                        billing_locked = True
                    other.rollback()
                break
            worker.join(0.05)
        worker.join(30)
    assert_error(result["r"], 503, "LOCK_TIMEOUT", BUSY)
    assert billing_locked, "医療機関の行を待つ前に請求先の行を取っていない"
    assert inst(party.db)["closing_day_type"] == "月末"


def test_UT_1420_営業事務は請求先と締め日区分と郵送とロット記載を直せない(party):
    add_billing(party.db, "B000000002")
    api = party.api("SALES_ADMIN")
    before = inst(party.db)
    for change in ({"billing_code": "B000000002"}, {"closing_day_type": "20日"},
                   {"invoice_mail_required": True}, {"lot_on_invoice": True}):
        r = api.put(URL, json=inst_change(party.db, **change))
        assert_error(r, 403, "FORBIDDEN", FORBIDDEN)
        assert inst(party.db) == before, change


def test_UT_1548_ほかの医療機関と同じEDI取引先コードにできない(party):
    set_inst(party.db, "H000000001", edi_partner_code="T0001")
    set_inst(party.db, "H000000002", version=2)
    api = party.api("SALES_ADMIN")
    r = api.put(f"{INST}/H000000002", json=inst_change(party.db, "H000000002", edi_partner_code="T0001"))
    assert_error(r, 409, "DUPLICATE_KEY", DUPLICATE)
    row = inst(party.db, "H000000002")
    assert (row["edi_partner_code"], row["version"]) == (None, 2)


def test_UT_1549_空のEDI取引先コードは重なってよい(party):
    set_inst(party.db, "H000000002", version=2)
    assert inst(party.db)["edi_partner_code"] is None
    api = party.api("SALES_ADMIN")
    r = api.put(f"{INST}/H000000002", json=inst_change(party.db, "H000000002"))
    assert_status(r, 200)
    assert inst(party.db, "H000000002")["edi_partner_code"] is None


def test_UT_1550_情報システム部はWeb注文とEDIの3項目を直せる(party):
    set_inst(party.db, "H000000001", version=2)
    api = party.api("IT_ADMIN")
    r = api.put(URL, json=inst_change(party.db, web_order_enabled=True, edi_enabled=True, edi_partner_code="T0001"))
    assert assert_status(r, 200)["version"] == 3
    row = inst(party.db)
    assert (row["web_order_enabled"], row["edi_enabled"], row["edi_partner_code"], row["version"]) == (
        True, True, "T0001", 3)


def test_UT_1551_情報システム部がほかの項目も変えると全部変えない(party):
    set_inst(party.db, "H000000001", version=2)
    api = party.api("IT_ADMIN")
    before = inst(party.db)
    r = api.put(URL, json=inst_change(party.db, web_order_enabled=True, institution_name="架空中央病院"))
    assert_error(r, 403, "FORBIDDEN", FORBIDDEN)
    assert inst(party.db) == before


def test_UT_1531_変更は履歴テーブルに直した後の行を足す(party):
    set_inst(party.db, "H000000001", version=3)
    api = party.api("SALES_ADMIN")
    where = "institution_code = 'H000000001'"
    count = party.db.count("medical_institution_history", where)
    assert_status(api.put(URL, json=inst_change(party.db, institution_name="架空中央病院")), 200)
    rows = party.db.all(f"SELECT * FROM medical_institution_history WHERE {where} ORDER BY history_no")
    assert len(rows) == count + 1
    assert (rows[-1]["operation"], rows[-1]["institution_name"], rows[-1]["version"]) == ("更新", "架空中央病院", 4)


def test_UT_700_営業の検索は担当の医療機関だけを返す(party):
    for n in (3, 4, 5):
        add_inst(party.db, f"H00000000{n}", f"架空病院 {n}")
    eigyo = party.user("SALES")
    for code in ("H000000001", "H000000003"):
        set_inst(party.db, code, sales_rep_no=eigyo.employee_no)
    api = party.api("SALES")
    body = assert_status(api.get(INST, params={"keyword": "架空"}), 200)
    assert sorted(i["institution_code"] for i in body["items"]) == ["H000000001", "H000000003"]
    assert body["total"] == 2


def test_UT_1322_一覧が1000件を超えると返さない(party):
    party.db.execute(
        "INSERT INTO medical_institution (institution_code, institution_name, institution_type, billing_code, "
        "office_code, closing_day_type, invoice_mail_required, lot_on_invoice, consignment_enabled, "
        "web_order_enabled, edi_enabled, trade_status, created_by, created_program, updated_by, updated_program) "
        "SELECT 'M' || lpad(n::text, 9, '0'), '架空診療所 ' || n, '診療所', 'B000000001', 'S01', '月末', false, false, "
        "false, false, false, '取引中', 'BATCH', 'TEST', 'BATCH', 'TEST' FROM generate_series(1, 1001 - "
        "(SELECT count(*)::int FROM medical_institution WHERE institution_name LIKE '%%架空%%')) AS n", [])
    assert party.db.count("medical_institution", "institution_name LIKE %s", ["%架空%"]) == 1001
    api = party.api("SALES_ADMIN")
    r = api.get(INST, params={"keyword": "架空"})
    assert_error(r, 422, "RESULT_LIMIT_OVER", "条件に合う医療機関が 1,000 件を超えました。条件を絞ってください")
    assert "items" not in r.json()


def _with_contacts(party):
    set_inst(party.db, "H000000001", postal_code="000-0001", address="架空県架空市病院町1", phone_no="00-0000-0001")
    add_dest(party.db, "D000000001")
    add_dest(party.db, "D000000002")
    party.db.execute("UPDATE delivery_destination SET phone_no = '00-0000-0002'")


def test_UT_1469_照会は住所と電話番号を返し参照を記録する(party):
    _with_contacts(party)
    api = party.api("SALES_ADMIN", "U0002")
    mark = party.log_mark()
    body = assert_status(api.get(URL), 200)
    assert (body["address"], body["phone_no"]) == ("架空県架空市病院町1", "00-0000-0001")
    assert [(d["address"], d["phone_no"]) for d in body["destinations"]] == [("架空県架空市2", "00-0000-0002")] * 2
    logs = party.new_logs(mark)
    assert [(x["operation_type"], x["user_id"]) for x in logs] == [("参照", "U0002")]


def test_UT_1470_参照の記録を書けないと住所を返さない(party):
    _with_contacts(party)
    api = party.api("SALES_ADMIN")
    party.db.break_operation_log()
    r = api.get(URL)
    assert_error(r, 500, "OPERATION_LOG_FAILED")
    for secret in ("架空県架空市病院町1", "00-0000-0001", "架空県架空市2"):
        assert secret not in body_text(r)


def test_UT_842_経理が医療機関を法人一括の請求先に移すと締め日区分がそろう(party):
    add_billing(party.db, "B000000061", "架空医療法人", "法人一括", "月末")
    codes = ("H000000011", "H000000012", "H000000013")
    for code in codes:
        add_inst(party.db, code, closing_day_type="20日")
    api = party.api("ACCOUNTING")
    for code in codes:
        body = inst_change(party.db, code, billing_code="B000000061")
        del body["closing_day_type"]
        assert_status(api.put(f"{INST}/{code}", json=body), 200)
    for code in codes:
        row = inst(party.db, code)
        assert (row["billing_code"], row["closing_day_type"]) == ("B000000061", "月末")
    assert party.db.count("billing_party", "billing_code = 'B000000061'") == 1
