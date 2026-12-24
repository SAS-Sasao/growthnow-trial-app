"""納品先の登録と変更（API-042・043）。仕様: specs/unit/sales/FN-032.yaml。"""
from __future__ import annotations

import threading

from master_party_support import (BUSY, DEST, DUPLICATE, INST, STALE, add_dest, add_dests, assert_error,
                                  assert_status, body_text, dest, dest_body, dest_change, hold_institution, inst)

URL = f"{INST}/H000000001/destinations"
LIMIT = "納品先は 40 までです"


def _count(db):
    return db.count("delivery_destination", "institution_code = 'H000000001'")


def test_UT_685_同じ納品先コードは足せない(party):
    add_dest(party.db, "D000000001")
    api = party.api("SALES_ADMIN")
    r = api.post(URL, json=dest_body("D000000001"))
    assert_error(r, 409, "DUPLICATE_KEY", DUPLICATE)
    assert _count(party.db) == 1


def test_UT_686_41件目の納品先は足せない(party):
    add_dests(party.db, 40)
    api = party.api("SALES_ADMIN")
    r = api.post(URL, json=dest_body("D000000041"))
    assert_error(r, 422, "DESTINATION_LIMIT_OVER", LIMIT)
    assert _count(party.db) == 40


def test_UT_687_40件目の納品先は足せる(party):
    add_dests(party.db, 39)
    api = party.api("SALES_ADMIN")
    version = inst(party.db)["version"]
    r = api.post(URL, json=dest_body("D000000040"))
    assert assert_status(r, 201)["version"] == 1
    assert _count(party.db) == 40
    assert dest(party.db, "D000000040")["version"] == 1
    assert inst(party.db)["version"] == version


def test_UT_688_古い版で出荷物流センターを直すと衝突(party):
    add_dest(party.db, "D000000001", version=5)
    api = party.api("SALES_ADMIN")
    r = api.put(f"{DEST}/D000000001", json=dest_change(party.db, center_code="C02", version=4))
    assert_error(r, 409, "VERSION_CONFLICT", STALE)
    row = dest(party.db)
    assert (row["center_code"], row["version"]) == ("C01", 5)


def test_UT_945_操作記録を書けないと納品先は増えない(party):
    add_dests(party.db, 3)
    api = party.api("SALES_ADMIN")
    party.db.break_operation_log()
    r = api.post(URL, json=dest_body("D000000004"))
    assert_error(r, 500, "OPERATION_LOG_FAILED")
    assert _count(party.db) == 3
    assert dest(party.db, "D000000004") is None


def test_UT_946_操作記録を書けないと納品先は変わらない(party):
    add_dest(party.db, "D000000001", version=5)
    api = party.api("SALES_ADMIN")
    party.db.break_operation_log()
    r = api.put(f"{DEST}/D000000001", json=dest_change(party.db, center_code="C02"))
    assert_error(r, 500, "OPERATION_LOG_FAILED")
    row = dest(party.db)
    assert (row["center_code"], row["version"]) == ("C01", 5)


def test_UT_1325_部署コードをほかの納品先と同じにできない(party):
    add_dest(party.db, "D000000001", department="OPE01")
    add_dest(party.db, "D000000002", department="OPE02")
    api = party.api("SALES_ADMIN")
    r = api.put(f"{DEST}/D000000002", json=dest_change(party.db, "D000000002", hospital_department_code="OPE01"))
    assert_error(r, 409, "DUPLICATE_KEY", DUPLICATE)
    assert dest(party.db, "D000000002")["hospital_department_code"] == "OPE02"


def test_UT_1464_部署コードの重なる納品先は足せない(party):
    add_dest(party.db, "D000000001", department="01")
    api = party.api("SALES_ADMIN")
    r = api.post(URL, json=dest_body("D000000002", hospital_department_code="01"))
    assert_error(r, 409, "DUPLICATE_KEY", DUPLICATE)
    assert _count(party.db) == 1


def test_UT_1465_版が合っても部署コードが重なれば直さない(party):
    add_dest(party.db, "D000000001", department="01")
    add_dest(party.db, "D000000002", department="02", version=1)
    api = party.api("SALES_ADMIN")
    r = api.put(f"{DEST}/D000000002",
                json=dest_change(party.db, "D000000002", hospital_department_code="01", version=1))
    assert_error(r, 409, "DUPLICATE_KEY", DUPLICATE)
    row = dest(party.db, "D000000002")
    assert (row["hospital_department_code"], row["version"]) == ("02", 1)


def test_UT_1466_医療機関の行を持たれていると納品先は足さない(party):
    api = party.api("SALES_ADMIN")
    with hold_institution():
        r = api.post(URL, json=dest_body("D000000001"))
    assert_error(r, 503, "LOCK_TIMEOUT", BUSY)
    assert _count(party.db) == 0


def test_UT_1467_40件目と41件目を同時に送ると1件だけ登録する(party):
    add_dests(party.db, 39)
    party.user("SALES_ADMIN")
    party.user("SALES_ADMIN", "jimu02")
    apis = [party.api("SALES_ADMIN"), party.api("SALES_ADMIN", "jimu02")]
    responses = [None, None]

    def send(index, code):
        responses[index] = apis[index].post(URL, json=dest_body(code))

    threads = [threading.Thread(target=send, args=(i, code))
               for i, code in enumerate(("D000000040", "D000000041"))]
    # 医療機関の行を先に持って 2 件を並べ、離してから順に処理させる（待ちの上限 5 秒より短く持つ）
    with hold_institution(seconds=1.5):
        for t in threads:
            t.start()
        for t in threads:
            t.join(30)
    assert sorted(r.status_code for r in responses) == [201, 422], [
        (r.status_code, body_text(r)) for r in responses]
    refused = next(r for r in responses if r.status_code == 422)
    assert_error(refused, 422, "DESTINATION_LIMIT_OVER", LIMIT)
    assert _count(party.db) == 40


def test_UT_1502_医療機関の行を持たれていると納品先は直さない(party):
    add_dest(party.db, "D000000001", version=1)
    api = party.api("SALES_ADMIN")
    body = dest_change(party.db, center_code="C02")
    with hold_institution():
        r = api.put(f"{DEST}/D000000001", json=body)
    assert_error(r, 503, "LOCK_TIMEOUT", BUSY)
    row = dest(party.db)
    assert (row["center_code"], row["version"]) == ("C01", 1)
