"""定時のジョブ(MD-30)。起動と結果を job_log に残し、二重の起動はアドバイザリロックで止める(DP-05)。"""
from __future__ import annotations

import logging
from pathlib import Path

from ..adapter.bootstrap import master_org
from ..adapter.bootstrap.shared import Shared
from ..adapter.persistence import AdvisoryJobLock, SqlJobLog, SqlPurgeStore
from ..application.audit_app import PurgeExpiredData
from ..application.common import system_clock
from ..application.master_app.initial_data import describe

log = logging.getLogger("growthnow_trial.jobs")

JOBS = ("BT-10", "BT-14", "BT-16")


def _run_master(job_id: str, settings, clock, files: Path | None) -> int:
    """BT-10・BT-16。終了コードは 0(正常)・1(異常・見送り)。ジョブ記録とロックはユースケースが持つ。"""
    engine = settings.engine()
    try:
        cases = master_org.compose(Shared(engine, clock))
        if job_id == "BT-10":
            status = cases.license_notice.run()
        else:
            result = cases.initial_data.execute(files)
            status = result.status
            log.info("%s %s %s\n%s", job_id, status, result.message or "", describe(result.files))
        return 0 if status == "正常終了" else 1
    except Exception as exc:  # noqa: BLE001  ジョブ記録を書けない失敗。例外の文は値を含みうるので出さない
        log.error("ジョブが失敗した（%s %s）", job_id, type(exc).__name__)
        return 1
    finally:
        engine.dispose()


def run(job_id: str, settings, *, clock=None, delete_retained: bool = False, files: Path | None = None) -> int:
    """1 回動かす。終了コードは 0(正常)・1(異常)・2(知らないジョブ・指定の不足)。

    BT-14 の見送りは 0、BT-10・BT-16 の見送りは 1。files は BT-16 が読むフォルダ。
    delete_retained は、承認の後に人が起動する保存期間超過の操作記録の削除(DC-126)。
    """
    if job_id not in JOBS:
        log.error("知らないジョブ: %s", job_id)
        return 2
    if job_id == "BT-16" and files is None:
        log.error("BT-16 は読み込むフォルダを指定する")
        return 2
    clock = clock or system_clock
    if job_id != "BT-14":
        return _run_master(job_id, settings, clock, files)
    engine = settings.engine()
    purge_engine = settings.engine(purge=True)
    try:
        trigger = "手動" if delete_retained else "定時"
        journal = SqlJobLog(engine)
        with AdvisoryJobLock(engine).hold(job_id) as got:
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
