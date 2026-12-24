"""定時のジョブ(MD-30)。起動と結果を job_log に残し、二重の起動はアドバイザリロックで止める(DP-05)。"""
from __future__ import annotations

import logging

from ..adapter.persistence import AdvisoryJobLock, SqlJobLog, SqlPurgeStore
from ..application.audit_app import PurgeExpiredData
from ..application.common import system_clock

log = logging.getLogger("growthnow_trial.jobs")

JOBS = ("BT-14",)


def run(job_id: str, settings, *, clock=None, delete_retained: bool = False) -> int:
    """1 回動かす。終了コードは 0(正常・見送り)・1(異常)・2(知らないジョブ)。

    delete_retained は、承認の後に人が起動する保存期間超過の操作記録の削除(DC-126)。
    """
    if job_id not in JOBS:
        log.error("知らないジョブ: %s", job_id)
        return 2
    clock = clock or system_clock
    engine = settings.engine()
    purge_engine = settings.engine(purge=True)
    try:
        trigger = "手動" if delete_retained else "定時"
        journal = SqlJobLog(engine)
        with AdvisoryJobLock(engine).hold(f"job:{job_id}") as got:
            if not got:
                row = journal.start(job_id, trigger, clock(), "見送り")
                journal.finish(row, clock(), "見送り", 0, "前の回が動いているため見送った")
                return 0
            row = journal.start(job_id, trigger, clock(), "実行中")
            try:
                use_case = PurgeExpiredData(SqlPurgeStore(engine, purge_engine), clock)
                count, detail = use_case.run(delete_retained=delete_retained)
            except Exception as exc:  # noqa: BLE001  例外の文は値を含みうるので、種類だけを残す
                log.error("ジョブが失敗した（%s %s）", job_id, type(exc).__name__)
                journal.finish(row, clock(), "異常終了", 0, type(exc).__name__)
                return 1
            journal.finish(row, clock(), "正常終了", count, detail)
            return 0
    finally:
        engine.dispose()
        purge_engine.dispose()
