"""ジョブ記録(EN-051)・保存期間超過データの削除。"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine

from ...domain.access_codes import BATCH_USER_ID as WRITER


def write_job_end(connection, job_run_id: int, finished_at, status: str, count: int, detail: str) -> None:
    """ジョブ記録の終わりを書く。connection は接続か、業務の取引の session。"""
    connection.execute(
        text(
            "UPDATE job_log SET finished_at = :at, run_status = :status, processed_count = :count, "
            "result_detail = :detail, updated_at = now(), version = version + 1 WHERE job_run_id = :id"
        ),
        {"id": job_run_id, "at": finished_at, "status": status, "count": count, "detail": detail},
    )


class SqlJobLog:
    def __init__(self, engine: Engine):
        self.engine = engine

    def start(self, job_id: str, trigger: str, started_at, status: str, *, started_by: str | None = None) -> int:
        with self.engine.begin() as conn:
            return conn.execute(
                text(
                    "INSERT INTO job_log (job_id, trigger_type, started_by, started_at, finished_at, run_status, "
                    "created_by, created_program, updated_by, updated_program) VALUES (:job, :trigger, :started_by, :at, "
                    "CASE WHEN :status = '見送り' THEN CAST(:at AS timestamptz) END, :status, :w, :job, :w, :job) "
                    "RETURNING job_run_id"
                ),
                {
                    "job": job_id,
                    "trigger": trigger,
                    "started_by": started_by,
                    "at": started_at,
                    "status": status,
                    "w": WRITER,
                },
            ).scalar()

    def finish(self, job_run_id: int, finished_at, status: str, count: int, detail: str) -> None:
        with self.engine.begin() as conn:
            write_job_end(conn, job_run_id, finished_at, status, count, detail)


class SqlPurgeStore:
    """1 回の呼び出しが 1 つの取引。操作記録は削除だけの権限の接続(app_purge)で消す。"""

    def __init__(self, engine: Engine, purge_engine: Engine):
        self.engine = engine
        self.purge_engine = purge_engine

    @staticmethod
    def _delete(engine: Engine, table: str, column: str, before, limit: int) -> int:
        with engine.begin() as conn:
            return conn.execute(
                text(
                    f"DELETE FROM {table} WHERE ctid IN (SELECT ctid FROM {table} WHERE {column} < :before "
                    f"ORDER BY {column} LIMIT :limit)"
                ),
                {"before": before, "limit": limit},
            ).rowcount

    def delete_expired_receipts(self, now, limit: int) -> int:
        return self._delete(self.engine, "idempotency_log", "expires_at", now, limit)

    def delete_expired_sessions(self, now, limit: int) -> int:
        return self._delete(self.engine, "session", "expires_at", now, limit)

    def count_operation_logs_before(self, before) -> int:
        with self.purge_engine.connect() as conn:
            return conn.execute(
                text("SELECT count(*) FROM operation_log WHERE operated_at < :before"), {"before": before}
            ).scalar()

    def delete_operation_logs_before(self, before, limit: int) -> int:
        # app_purge は SELECT と DELETE だけを持つ。ctid の読み出しは SELECT の権限でできる
        with self.purge_engine.begin() as conn:
            return conn.execute(
                text(
                    "DELETE FROM operation_log WHERE log_no IN (SELECT log_no FROM operation_log "
                    "WHERE operated_at < :before ORDER BY operated_at LIMIT :limit)"
                ),
                {"before": before, "limit": limit},
            ).rowcount
