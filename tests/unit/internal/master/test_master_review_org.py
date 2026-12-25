"""レビューの指摘の反映(暦の操作記録・履歴の表の欠け・初期データ・古い版の保存)。補助は tests/unit/master/org。"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

ACCESS = pathlib.Path(__file__).resolve().parents[2] / "access"
ORG = pathlib.Path(__file__).resolve().parents[2] / "master" / "org"
sys.path.insert(0, str(ACCESS))
sys.path.insert(0, str(ORG))

import master_org_support as s  # noqa: E402
from support import assert_ok  # noqa: E402

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_org_review", ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)
access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env


def _login(env, login_id, role):
    env.clock.set("2028-12-01T09:00:00+09:00")
    return env.login(s.user(env, login_id, role))


def test_暦の操作記録は日と項目の名前と年を持つ(env, db):
    s.add_center(db)
    s.add_calendar(db, "2029-01-09", False, "架空の休み")
    api = _login(env, "joho01", "IT_ADMIN")
    assert_ok(api.put(s.CALENDAR, json={"days": [s.calendar_day("2029-01-08", False, "成人の日")],
                                        "delete_dates": ["2029-01-09"]}))
    log = s.operation_logs(db)[-1]
    assert log["target_key"] == "2029"
    assert log["operation_detail"] == "2029-01-08 営業日・祝日名、2029-01-09 既定に戻す"


def test_センター稼働日の操作記録と日が多いときは件数と範囲(env, db):
    s.add_center(db)
    api = _login(env, "butsu01", "LOGISTICS")
    assert_ok(api.put(s.CENTER_DAYS, json={"center_code": "0001", "days": [s.center_day("2029-01-14", True)]}))
    log = s.operation_logs(db)[-1]
    assert (log["target_key"], log["operation_detail"]) == ("0001/2029", "2029-01-14 稼働")
    days = [s.center_day(f"2029-03-{n:02d}", False) for n in range(1, 32)]
    assert_ok(api.put(s.CENTER_DAYS, json={"center_code": "0001", "days": days}))
    assert s.operation_logs(db)[-1]["operation_detail"] == "変更 31 日（2029-03-01〜2029-03-31）の稼働"


def test_版が違えば暦は全部戻り文言はdetailで先の人の変更が残る(env, db):
    s.add_center(db)
    s.add_calendar(db, "2029-01-08", False, "成人の日")
    first, second = _login(env, "joho01", "IT_ADMIN"), _login(env, "joho02", "IT_ADMIN")
    assert_ok(first.put(s.CALENDAR, json={"days": [s.calendar_day("2029-01-08", False, "先の直し", 1)]}))
    response = second.put(s.CALENDAR, json={"days": [s.calendar_day("2029-01-02", False, "後の直し"),
                                                     s.calendar_day("2029-01-08", True, None, 1)]})
    assert (response.status_code, response.json()["code"]) == (409, "VERSION_CONFLICT")
    assert response.json()["detail"].startswith("他の人が先に更新しました")
    assert s.calendar_row(db, "2029-01-08")["holiday_name"] == "先の直し"
    assert s.calendar_row(db, "2029-01-02") is None


def test_発行元の版の衝突は文言がdetailで先の人の変更が残る(env, db):
    s.add_issuer(db)
    first, second = _login(env, "keiri01", "ACCOUNTING"), _login(env, "keiri02", "ACCOUNTING")
    assert_ok(second.put(s.ISSUER, json=s.issuer_body(version=1, address="架空県架空市 2 丁目")))
    response = first.put(s.ISSUER, json=s.issuer_body(version=1, phone_no="00-0000-9999"))
    assert (response.status_code, response.json()["code"]) == (409, "VERSION_CONFLICT")
    assert response.json()["detail"].startswith("他の人が先に更新しました")
    row = s.issuer_row(db)
    assert (row["address"], row["phone_no"], row["version"]) == ("架空県架空市 2 丁目", "00-0000-0000", 2)


def test_履歴を持つ表に履歴の表が無ければ例外にして更新を戻す(env, db, monkeypatch):
    from growthnow_trial.adapter.bootstrap.shared import Shared
    from growthnow_trial.adapter.persistence import history
    from growthnow_trial.adapter.persistence.rows import insert_row
    from growthnow_trial.application.common import Actor

    monkeypatch.setattr(history, "_columns", {})
    db.execute("DROP TABLE sales_office_history")
    engine = env.settings().engine()
    try:
        with pytest.raises(history.MissingHistoryTable):
            with Shared(engine, env.clock).uow_factory()() as work:
                insert_row(work.session, "sales_office",
                           {"office_code": "S09", "office_name": "架空第九営業所", "office_type": "営業所"},
                           Actor("BATCH", "TEST"), ("office_code",))
    finally:
        engine.dispose()
    assert db.count("sales_office", "office_code = %s", ["S09"]) == 0


def test_初期データの役割は役割コードごとの利用者区分が固定(env, db):
    s.wipe(db)
    result = s.register(env, {"role": [["SALES", "営業", "医療機関担当者", ""],
                                       ["HOSPITAL_ORDER", "注文の担当", "医療機関担当者", ""]]})
    errors = s.rejected(result, "role")
    assert [(e.line_no, e.item) for e in errors] == [(1, "利用者区分")]


def test_初期データの文字は制御文字と改行を受けない(env, db):
    s.wipe(db)
    result = s.register(env, {"sales_office": [["S01", "架空\n営業所", "営業所", ""]]})
    assert [(e.line_no, e.item) for e in s.rejected(result, "sales_office")] == [(1, "営業所名")]


def test_初期データは大きすぎるファイルを読まない(env, db):
    s.wipe(db)
    rows = [["S%03d" % n, "架空" * 30, "営業所", "0" * 20] for n in range(30_000)]
    result = s.register(env, {"sales_office": rows})
    errors = s.rejected(result, "sales_office")
    assert [(e.line_no, e.item) for e in errors] == [(0, "ファイル")]
    assert "大きすぎ" in errors[0].reason
