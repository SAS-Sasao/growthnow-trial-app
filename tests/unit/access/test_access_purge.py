"""FN-043 保存期間超過データ削除（BT-14 の受付記録とセッション。specs/unit/sales/FN-043.yaml）。"""
from __future__ import annotations

import uuid

from audit_support import run_job
from support import ts

AT_THREE = "2027-04-06T03:00:00+09:00"


def _job_runs(db):
    return db.all("SELECT * FROM job_log WHERE job_id = 'BT-14' ORDER BY job_run_id")


def test_UT_989_24時間を過ぎた受付記録だけを消す(env, db):
    env.clock.set(AT_THREE)
    keys = {}
    for name, received, expires in (
            ("A", "2027-04-05T02:59:00+09:00", "2027-04-06T02:59:00+09:00"),
            ("B", "2027-04-05T03:00:00+09:00", "2027-04-06T03:00:00+09:00"),
            ("C", "2027-04-05T03:01:00+09:00", "2027-04-06T03:01:00+09:00")):
        keys[name] = str(uuid.uuid4())
        db.insert("idempotency_log", idempotency_key=keys[name], user_id="BATCH", api_id="API-001",
                  request_hash="0" * 64, record_status="済", response_status=201, received_at=received,
                  expires_at=expires)

    def remaining():
        return sorted(r["idempotency_key"] for r in db.all("SELECT idempotency_key FROM idempotency_log"))

    assert run_job(env, "BT-14") == 0
    assert remaining() == sorted([keys["B"], keys["C"]])
    first = _job_runs(db)[0]
    assert first["run_status"] == "正常終了"
    assert first["processed_count"] == 1
    assert "受付記録" in first["result_detail"] or "idempotency_log" in first["result_detail"]
    assert run_job(env, "BT-14") == 0
    assert remaining() == sorted([keys["B"], keys["C"]])


def test_UT_1493_期限を過ぎたセッションだけを消す(env, db):
    env.clock.set(AT_THREE)
    for name, expires in (("a", "2027-04-06T02:59:59+09:00"), ("b", "2027-04-06T03:00:01+09:00")):
        db.insert("session", session_hash=name * 64, user_id="BATCH", started_at=ts("2027-04-06T02:00:00+09:00"),
                  last_accessed_at=ts("2027-04-06T02:00:00+09:00"), expires_at=ts(expires),
                  password_change_required=False)
    assert run_job(env, "BT-14") == 0
    assert [s["session_hash"] for s in db.sessions()] == ["b" * 64]
    assert [r["run_status"] for r in _job_runs(db)] == ["正常終了"]
