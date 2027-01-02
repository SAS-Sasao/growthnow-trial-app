"""定時のジョブ(MD-30)。起動と結果を job_log に残し、二重の起動はアドバイザリロックで止める(DP-05)。"""

from __future__ import annotations

import logging
from pathlib import Path

from ..adapter.bootstrap import master_org
from ..adapter.bootstrap.shared import Shared
from ..adapter.persistence import AdvisoryJobLock, SqlJobLog, SqlPurgeStore
from ..application.audit_app import PurgeExpiredData
from ..application.common import system_clock
from ..application.common.job_run import DONE, FAILED, JobEnd, run_job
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
        return 0 if status == DONE else 1
    except Exception as exc:  # noqa: BLE001  ジョブ記録を書けない失敗。例外の文は値を含みうるので出さない
        log.error("ジョブが失敗した（%s %s）", job_id, type(exc).__name__)
        return 1
    finally:
        engine.dispose()


def _run_purge(job_id: str, settings, clock, delete_retained: bool) -> int:
    """BT-14。見送りは 0。"""
    engine = settings.engine()
    purge_engine = settings.engine(purge=True)

    def work(_run_id: int) -> JobEnd:
        use_case = PurgeExpiredData(SqlPurgeStore(engine, purge_engine), clock)
        return JobEnd(DONE, *use_case.run(delete_retained=delete_retained))

    try:
        status = run_job(
            job_id,
            lock=AdvisoryJobLock(engine),
            journal=SqlJobLog(engine),
            clock=clock,
            trigger="手動" if delete_retained else "定時",
            work=work,
        )
        return 1 if status == FAILED else 0
    finally:
        engine.dispose()
        purge_engine.dispose()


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
    if job_id == "BT-14":
        return _run_purge(job_id, settings, clock, delete_retained)
    return _run_master(job_id, settings, clock, files)
