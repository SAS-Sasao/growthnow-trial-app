"""FN-048 RegisterInitialData.execute（UT-1345〜1351・1441〜1443・1552）。"""
from __future__ import annotations

import datetime as dt

from master_org_support import (
    INVOICE_NUMBER, LOCKED_MESSAGE, ORDER, REJECTED, center_rows, counts, cut_on_insert, file_results,
    hold_job_lock, job_logs, office_rows, register, rejected, role_rows, run_job, seven_files,
    tax_row, wipe,
)

TABLE_COUNTS = {"device_category": 3, "license_kind": 2, "sales_office": 2, "distribution_center": 2,
                "tax_type": 1, "number_sequence": 4, "role": 15}


def table_counts(db) -> dict:
    return {table: db.count(table) for table in TABLE_COUNTS}


def next_value(db) -> int:
    return db.scalar("SELECT next_value FROM number_sequence WHERE number_type = %s", [INVOICE_NUMBER])


def add_tax(db, valid_from, valid_to="9999-12-31"):
    db.insert("tax_type", tax_code="T010", valid_from=dt.date.fromisoformat(valid_from),
              valid_to=dt.date.fromisoformat(valid_to), tax_name="課税", tax_rate="10.0")


def tax_periods(db) -> list[tuple]:
    rows = db.all("SELECT valid_from, valid_to FROM tax_type WHERE tax_code = 'T010' ORDER BY valid_from")
    return [(r["valid_from"].isoformat(), r["valid_to"].isoformat()) for r in rows]


def test_UT_1345_7本を決まった順に入れて件数を返す(env, db):
    wipe(db)
    result = register(env, seven_files())
    assert result.status == "正常終了"
    assert [f.name.removesuffix(".csv") for f in result.files] == ORDER
    assert counts(result) == {table: (n, 0) for table, n in TABLE_COUNTS.items()}
    assert table_counts(db) == TABLE_COUNTS
    assert db.one("SELECT * FROM sales_office WHERE office_code = 'S01'")["office_name"] == "東営業所"
    assert db.one("SELECT * FROM distribution_center WHERE center_code = '0001'")["saturday_open"] is True
    log = job_logs(db)[-1]
    assert (log["run_status"], log["trigger_type"], log["started_by"]) == ("正常終了", "手動", "BATCH")
    assert log["finished_at"] is not None


def test_UT_1346_同じ7本を流し直しても行は増えない(env, db):
    wipe(db)
    register(env, seven_files())
    query = "SELECT number_type, next_value FROM number_sequence ORDER BY number_type"
    sequences = db.all(query)
    result = register(env, seven_files())
    assert result.status == "正常終了"
    assert sum(f.inserted for f in result.files) == 0
    assert sum(f.updated for f in result.files) == 29
    assert table_counts(db) == TABLE_COUNTS
    assert db.all(query) == sequences


def test_UT_1347_1行でも誤りがあるファイルは入れず他は続ける(env, db):
    wipe(db)
    offices = office_rows() + [["S03", "南営業所", "営業所", ""]]
    offices[1][0] = ""
    result = register(env, {"sales_office": offices, "tax_type": [tax_row()]})
    errors = rejected(result, "sales_office")
    assert [(e.line_no, e.item) for e in errors] == [(2, "営業所コード")]
    assert errors[0].reason
    assert db.count("sales_office") == 0
    assert db.count("tax_type") == 1
    assert counts(result)["tax_type"] == (1, 0)
    assert result.status == "異常終了"
    assert job_logs(db)[-1]["run_status"] == "異常終了"


def test_UT_1348_税区分の期間が1日重なれば入れない(env, db):
    wipe(db)
    add_tax(db, "2027-01-01", "2027-09-30")
    result = register(env, {"tax_type": [tax_row(valid_from="2027-09-30")]})
    rejected(result, "tax_type")
    assert tax_periods(db) == [("2027-01-01", "2027-09-30")]
    result = register(env, {"tax_type": [tax_row(valid_from="2027-10-01")]})
    assert counts(result)["tax_type"] == (1, 0)
    assert tax_periods(db) == [("2027-01-01", "2027-09-30"), ("2027-10-01", "9999-12-31")]


def test_UT_1349_採番の次番号は今の値より小さくできない(env, db):
    wipe(db)
    db.insert("number_sequence", number_type=INVOICE_NUMBER, next_value=45)
    result = register(env, {"number_sequence": [[INVOICE_NUMBER, "44"]]})
    rejected(result, "number_sequence")
    assert next_value(db) == 45
    result = register(env, {"number_sequence": [[INVOICE_NUMBER, "45"]]})
    assert result.status == "正常終了"
    assert counts(result)["number_sequence"] == (0, 1)
    assert next_value(db) == 45


def test_UT_1350_前の回がロックを持つ間は見送る(env, db):
    wipe(db)
    env.app
    release = hold_job_lock(db)
    try:
        result = register(env, {"sales_office": office_rows()})
    finally:
        release()
    assert (result.status, result.error_code, result.message) == ("見送り", "LOCK_TIMEOUT", LOCKED_MESSAGE)
    assert db.count("sales_office") == 0
    assert [log["run_status"] for log in job_logs(db)] == ["見送り"]


def test_UT_1351_途中で接続が切れたファイルは戻し先のファイルは残る(env, db):
    wipe(db)
    files = {"sales_office": office_rows(), "distribution_center": center_rows()}
    with cut_on_insert(db, "distribution_center", 2):
        assert run_job(env, files) == 1
    assert db.count("distribution_center") == 0
    assert db.count("sales_office") == 2
    assert job_logs(db)[-1]["run_status"] == "異常終了"
    result = register(env, files)
    assert result.status == "正常終了"
    assert counts(result) == {"sales_office": (0, 2), "distribution_center": (2, 0)}
    assert db.count("distribution_center") == 2


def test_UT_1441_区分に無い利用者区分の役割は入れない(env, db):
    wipe(db)
    roles = role_rows()
    roles[2][2] = "臨時"
    result = register(env, {"role": roles})
    assert [(e.line_no, e.item) for e in rejected(result, "role")] == [(3, "利用者区分")]
    assert db.count("role") == 0


def test_UT_1442_真偽の値と見出しの違うファイルは入れない(env, db):
    wipe(db)
    yes = center_rows()
    yes[0][3] = "はい"
    result = register(env, {"distribution_center": yes})
    assert rejected(result, "distribution_center")
    assert db.count("distribution_center") == 0
    japanese = ["物流センター", "物流センター名", "WMS の拠点コード", "土曜稼働", "状態"]
    result = register(env, {"distribution_center": center_rows()}, headers={"distribution_center": japanese})
    assert file_results(result)["distribution_center"].error_code == REJECTED
    assert db.count("distribution_center") == 0


def test_UT_1443_当てた後の行で重ならなければ2行とも入る(env, db):
    wipe(db)
    add_tax(db, "2027-01-01")
    result = register(env, {"tax_type": [tax_row(valid_from="2027-01-01", valid_to="2027-09-30"),
                                         tax_row(valid_from="2027-10-01")]})
    assert result.status == "正常終了"
    assert counts(result)["tax_type"] == (1, 1)
    assert tax_periods(db) == [("2027-01-01", "2027-09-30"), ("2027-10-01", "9999-12-31")]


def test_UT_1552_先に置いたBATCHは残り流し直しても1件(env, db):
    wipe(db)
    files = {"sales_office": office_rows(), "distribution_center": center_rows()}
    with cut_on_insert(db, "distribution_center", 1):
        assert run_job(env, files) == 1
    assert db.count("app_user", "user_id = 'BATCH'") == 1
    log = job_logs(db)[-1]
    assert (log["started_by"], log["run_status"]) == ("BATCH", "異常終了")
    assert db.count("distribution_center") == 0
    assert run_job(env, files) == 0
    assert db.count("app_user", "user_id = 'BATCH'") == 1
    assert db.count("distribution_center") == 2
