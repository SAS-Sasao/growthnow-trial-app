"""販売許可の登録と変更（API-044・045）。仕様: specs/unit/sales/FN-008・032.yaml。"""
from __future__ import annotations

from master_party_support import (DUPLICATE, FORBIDDEN, INST, STALE, add_inst, add_license, assert_error,
                                  assert_status, day, license_body, license_change_body, license_path, licenses)

URL = f"{INST}/H000000001/licenses"
INVALID = "入力に誤りがあります。印の付いた欄を直してください"


def _state(db, institution="H000000001"):
    return [(r["valid_from"], r["valid_to"], r["version"]) for r in licenses(db, institution)]


def test_UT_689_同じ種別と開始日の販売許可は足せない(party):
    add_license(party.db, valid_from="2025-04-01")
    api = party.api("QA_REGULATORY")
    r = api.post(URL, json=license_body(valid_from="2025-04-01"))
    assert_error(r, 409, "DUPLICATE_KEY", DUPLICATE)
    assert len(licenses(party.db)) == 1


def test_UT_690_無い販売許可種別は登録できない(party):
    api = party.api("QA_REGULATORY")
    r = api.post(URL, json=license_body(kind="L99"))
    assert_error(r, 422, "MASTER_NOT_FOUND", "マスタに無いコードです")
    assert licenses(party.db) == []


def test_UT_691_古い版で有効期限を直すと衝突(party):
    add_license(party.db, valid_to="2028-03-31", version=6)
    api = party.api("QA_REGULATORY")
    r = api.put(license_path(), json=license_change_body(5, "2030-03-31"))
    assert_error(r, 409, "VERSION_CONFLICT", STALE)
    assert _state(party.db) == [(day("2025-04-01"), day("2028-03-31"), 6)]


def test_UT_696_有効開始日が有効期限より後は登録しない(party):
    api = party.api("QA_REGULATORY")
    r = api.post(URL, json=license_body(valid_from="2028-04-01", valid_to="2028-03-31"))
    assert_error(r, 400, "VALIDATION_ERROR")
    assert licenses(party.db) == []


def test_UT_697_営業事務は販売許可を登録できない(party):
    api = party.api("SALES_ADMIN")
    r = api.post(URL, json=license_body(valid_from="2027-04-01"))
    assert_error(r, 403, "FORBIDDEN", FORBIDDEN)
    assert licenses(party.db) == []


def test_UT_947_操作記録を書けないと販売許可は増えない(party):
    api = party.api("QA_REGULATORY")
    party.db.break_operation_log()
    r = api.post(f"{INST}/H000000002/licenses", json=license_body(valid_from="2027-04-01", valid_to="2033-03-31"))
    assert_error(r, 500, "OPERATION_LOG_FAILED")
    assert licenses(party.db, "H000000002") == []


def test_UT_948_操作記録を書けないと有効期限は変わらない(party):
    add_license(party.db, valid_from="2026-04-01", valid_to="2032-03-31", version=2)
    api = party.api("QA_REGULATORY")
    party.db.break_operation_log()
    r = api.put(license_path(valid_from="2026-04-01"), json=license_change_body(2, "2033-03-31"))
    assert_error(r, 500, "OPERATION_LOG_FAILED")
    assert _state(party.db) == [(day("2026-04-01"), day("2032-03-31"), 2)]


def test_UT_1083_有効期限の変更は前後の値を操作記録に残す(party):
    add_license(party.db, valid_from="2026-04-01", valid_to="2032-03-31", version=2)
    api = party.api("QA_REGULATORY")
    mark = party.log_mark()
    r = api.put(license_path(valid_from="2026-04-01"), json=license_change_body(2, "2033-03-31"))
    assert assert_status(r, 200)["version"] == 3
    assert _state(party.db) == [(day("2026-04-01"), day("2033-03-31"), 3)]
    logs = party.new_logs(mark)
    assert len(logs) == 1
    detail = logs[0]["operation_detail"] or ""
    for part in ("有効期限", "2032-03-31", "2033-03-31"):
        assert part in detail, detail
    assert detail.index("2032-03-31") < detail.index("2033-03-31")


def test_UT_1421_期間の重なる販売許可も登録する(party):
    add_license(party.db, valid_from="2025-04-01", valid_to="2028-03-31")
    api = party.api("QA_REGULATORY")
    r = api.post(URL, json=license_body(valid_from="2027-04-01", license_no="架空許可-0002"))
    assert_status(r, 201)
    assert len(licenses(party.db)) == 2


def test_UT_1422_許可番号が空の販売許可は登録しない(party):
    api = party.api("QA_REGULATORY")
    r = api.post(URL, json=license_body(license_no=""))
    assert_error(r, 400, "VALIDATION_ERROR", INVALID)
    assert licenses(party.db) == []


def test_UT_112_同じ組の販売許可がある医療機関には足せない(party):
    add_inst(party.db, "1000000001", "架空総合病院")
    add_license(party.db, "1000000001", valid_from="2026-04-01", valid_to="2032-03-31")
    api = party.api("QA_REGULATORY")
    r = api.post(f"{INST}/1000000001/licenses", json=license_body(valid_from="2026-04-01", valid_to="2032-03-31"))
    assert_error(r, 409, "DUPLICATE_KEY", DUPLICATE)
    assert len(licenses(party.db, "1000000001")) == 1


def test_UT_113_無い医療機関の販売許可は作らない(party):
    api = party.api("QA_REGULATORY")
    r = api.post(f"{INST}/1000000099/licenses", json=license_body(valid_from="2027-04-01"))
    assert_error(r, 422, "MASTER_NOT_FOUND")
    assert party.db.count("sales_license") == 0


def test_UT_114_古い版で販売許可を直すと衝突(party):
    add_inst(party.db, "1000000001", "架空総合病院")
    add_license(party.db, "1000000001", valid_from="2026-04-01", valid_to="2032-03-31", version=2)
    api = party.api("QA_REGULATORY")
    r = api.put(license_path("1000000001", "2026-04-01"), json=license_change_body(1, "2033-03-31"))
    assert_error(r, 409, "VERSION_CONFLICT", STALE)
    assert _state(party.db, "1000000001") == [(day("2026-04-01"), day("2032-03-31"), 2)]
