"""初期データ登録(FN-048・BT-16)。ファイル 1 本を 1 つの取引にする。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from ...domain.access_codes import BATCH_USER_ID
from ..common import MESSAGES, Actor, Clock, JobLockPort
from ..common.job_run import DONE, FAILED, SKIPPED, JobEnd, run_job
from .initial_data_format import FILE_ITEM, FORMATS, RowError, TableFormat, read_file
from .initial_data_rules import check_rows, key_of

JOB_ID = "BT-16"
FUNCTION = "FN-048"
INITIAL_DATA_ROW_REJECTED = "INITIAL_DATA_ROW_REJECTED"
REJECTED_MESSAGE = "形に合わない行があるため、このファイルは取り込みませんでした"
NO_FILES_MESSAGE = "取り込むファイルがありません"
DETAIL_ROWS = 1000  # ジョブ記録に残す行の理由の上限(ファイルごと)


class InitialDataRepository(Protocol):
    def ensure_batch_user(self, actor: Actor) -> None: ...

    def existing(self, table: str, key: tuple[str, ...], keys: list[tuple]) -> dict[tuple, dict]: ...

    def insert(self, table: str, key: tuple[str, ...], values: dict, actor: Actor) -> None: ...

    def update(self, table: str, key: tuple[str, ...], values: dict, actor: Actor) -> None: ...


@dataclass(frozen=True)
class FileResult:
    name: str
    inserted: int = 0
    updated: int = 0
    error_code: str | None = None
    message: str | None = None
    rejected: tuple[RowError, ...] = ()


@dataclass(frozen=True)
class RunResult:
    status: str
    files: tuple[FileResult, ...] = ()
    error_code: str | None = None
    message: str | None = None


def _rejected(name: str, errors: list[RowError]) -> FileResult:
    return FileResult(
        name,
        error_code=INITIAL_DATA_ROW_REJECTED,
        message=REJECTED_MESSAGE,
        rejected=tuple(sorted(errors, key=lambda e: e.line_no)),
    )


def describe(files) -> str:
    """ジョブ記録とログに残す文。入力の値は含まない。"""
    lines = []
    for result in files:
        lines.append(f"{result.name}: 登録 {result.inserted} 件・更新 {result.updated} 件")
        if result.error_code:
            lines.append(f"{result.name}: {result.message}（{result.error_code}）")
            lines += [f"{result.name}: {e.line_no} 行目 {e.item} {e.reason}" for e in result.rejected[:DETAIL_ROWS]]
    return "\n".join(lines)


def _job_end(status: str, files: list[FileResult], note: str | None = None) -> JobEnd:
    count = sum(result.inserted + result.updated for result in files)
    return JobEnd(status, count, "\n".join(text for text in (note, describe(files)) if text))


class RegisterInitialData:
    def __init__(self, uow_factory: Callable, journal, lock: JobLockPort, clock: Clock):
        self.uow_factory = uow_factory
        self.journal = journal
        self.lock = lock
        self.clock = clock

    def execute(self, folder: Path) -> RunResult:
        actor = Actor(BATCH_USER_ID, FUNCTION)
        # 起動者の行を先に確定する(途中で失敗しても残る。DC-193)
        with self.uow_factory() as uow:
            uow.initial.ensure_batch_user(actor)
        files: list[FileResult] = []
        stopped: list[str] = []  # 途中で止めた例外の種類

        def work(_run_id: int) -> JobEnd:
            self._load(Path(folder), actor, files)
            if not files:
                return _job_end(FAILED, files, NO_FILES_MESSAGE)
            return _job_end(FAILED if any(result.error_code for result in files) else DONE, files)

        def on_error(exc: Exception) -> tuple[int, str]:
            stopped.append(type(exc).__name__)
            end = _job_end(FAILED, files, f"途中で止まった（{stopped[0]}）")
            return end.count, end.detail

        status = run_job(
            JOB_ID,
            lock=self.lock,
            journal=self.journal,
            clock=self.clock,
            trigger="手動",
            started_by=BATCH_USER_ID,
            work=work,
            on_error=on_error,
        )
        return self._result(status, files, bool(stopped))

    @staticmethod
    def _result(status: str, files: list[FileResult], stopped: bool) -> RunResult:
        if status == SKIPPED:
            return RunResult(SKIPPED, error_code="LOCK_TIMEOUT", message=MESSAGES["LOCK_TIMEOUT"])
        if stopped:
            return RunResult(FAILED, tuple(files), "INTERNAL_ERROR", MESSAGES["INTERNAL_ERROR"])
        if not files:
            return RunResult(FAILED, message=NO_FILES_MESSAGE)
        if status == FAILED:
            return RunResult(FAILED, tuple(files), INITIAL_DATA_ROW_REJECTED, REJECTED_MESSAGE)
        return RunResult(DONE, tuple(files))

    def _load(self, folder: Path, actor: Actor, files: list[FileResult]) -> None:
        for table_format in FORMATS:
            path = folder / f"{table_format.table}.csv"
            if path.is_file():
                files.append(self._load_file(path, table_format, actor))
        known = {f"{table_format.table}.csv" for table_format in FORMATS}
        for path in sorted(folder.glob("*.csv")):
            if path.name not in known:  # 名前の誤りを黙って飛ばさない
                files.append(_rejected(path.name, [RowError(0, FILE_ITEM, "取り込むテーブルの名前ではありません")]))

    def _load_file(self, path: Path, table_format: TableFormat, actor: Actor) -> FileResult:
        rows, errors = read_file(path, table_format)
        inserted = updated = 0
        with self.uow_factory() as uow:
            found, existing = check_rows(table_format, rows, uow.initial)
            errors += found
            if errors:
                return _rejected(path.name, errors)
            table, key = table_format.table, table_format.key
            for row in sorted(rows, key=lambda r: key_of(r, table_format)):
                if key_of(row, table_format) in existing:
                    uow.initial.update(table, key, row.values, actor)
                    updated += 1
                else:
                    uow.initial.insert(table, key, row.values, actor)
                    inserted += 1
        return FileResult(path.name, inserted, updated)
