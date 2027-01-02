"""ジョブの枠(DP-05)。ロックを取り、実行中の行を作り、終わりを残す。取れなければ見送りを残す。"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from . import Clock, JobLockPort

log = logging.getLogger("growthnow_trial.jobs")

RUNNING, DONE, FAILED, SKIPPED = "実行中", "正常終了", "異常終了", "見送り"
SKIPPED_NOTE = "前の回が動いているため見送った"


class JobJournal(Protocol):
    def start(self, job_id: str, trigger: str, started_at, status: str, *, started_by: str | None = None) -> int: ...

    def finish(self, job_run_id: int, finished_at, status: str, count: int, detail: str) -> None: ...


@dataclass(frozen=True)
class JobEnd:
    status: str
    count: int
    detail: str


def run_job(
    job_id: str,
    *,
    lock: JobLockPort,
    journal: JobJournal,
    clock: Clock,
    trigger: str,
    work: Callable[[int], JobEnd | None],
    started_by: str | None = None,
    on_error: Callable[[Exception], tuple[int, str]] | None = None,
) -> str:
    """実行状態を返す。

    work はジョブ記録の番号を受け、終わりの内容を返す。None は work が自分の取引で終わりを書いた(正常終了)。
    on_error は異常終了のときに残す件数と内容。無ければ例外の種類だけを残す。
    """
    with lock.hold(job_id) as got:
        if not got:
            run_id = journal.start(job_id, trigger, clock(), SKIPPED, started_by=started_by)
            journal.finish(run_id, clock(), SKIPPED, 0, SKIPPED_NOTE)
            return SKIPPED
        run_id = journal.start(job_id, trigger, clock(), RUNNING, started_by=started_by)
        try:
            end = work(run_id)
        except Exception as exc:  # noqa: BLE001  例外の文は値を含みうるので、種類だけを残す
            log.error("ジョブが失敗した（%s %s）", job_id, type(exc).__name__)
            count, detail = on_error(exc) if on_error else (0, type(exc).__name__)
            journal.finish(run_id, clock(), FAILED, count, detail)
            return FAILED
        if end is None:
            return DONE
        journal.finish(run_id, clock(), end.status, end.count, end.detail)
        return end.status
