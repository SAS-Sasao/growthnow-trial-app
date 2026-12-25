"""FN-043 の単体テストの補助。

RecordOperation と定時のジョブの呼び口は設計にも約束の文書にも無いので、ここ 1 か所で決める
（transaction・record_operation・run_job）。
"""
from __future__ import annotations

import contextlib

URL = "/api/internal/operation-logs"
LOG_FAILED = "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください"
LIMIT_OVER = "条件に合う操作記録が 1,000 件（CSV は 100,000 行）を超えました。条件を絞ってください"
OCTOBER = {"operated_at_from": "2027-10-01T00:00:00+09:00", "operated_at_to": "2027-10-31T23:59:59+09:00"}
AFTER_OCTOBER = "2027-11-01T09:00:00+09:00"  # ログインと照会の記録が 10 月の範囲に入らない時刻


def auditor(env, login_id="it01", role="IT_ADMIN", **kwargs):
    """10 月より後の時刻でログインした呼び出し口。"""
    env.clock.set(AFTER_OCTOBER)
    return env.login(env.add_user(login_id, [role], **kwargs))


def add_logs(db, count, user_id="BATCH", operation_type="参照", result="成功"):
    """2027-10-01 0 時から 1 秒おきに count 行入れる。"""
    db.execute(
        "INSERT INTO operation_log (user_id, operated_at, operation_type, function_id, result, "
        "created_by, created_program, updated_by, updated_program) "
        "SELECT %s, timestamptz '2027-10-01 00:00:00+09' + make_interval(secs => g), %s, 'SC-23', %s, "
        "'BATCH', 'TEST', 'BATCH', 'TEST' FROM generate_series(1, %s) AS g",
        [user_id, operation_type, result, count])


@contextlib.contextmanager
def transaction():
    """試験の DB の取引（MD-24 の SqlAlchemyUnitOfWork。成功でコミット・例外でロールバック）。"""
    import sqlalchemy

    from growthnow_trial.adapter.persistence import SqlAlchemyUnitOfWork

    engine = sqlalchemy.create_engine("postgresql+psycopg://")  # PG* の環境の変数でつなぐ
    try:
        with SqlAlchemyUnitOfWork(engine) as uow:
            yield uow
    finally:
        engine.dispose()


def execute(uow, sql):
    import sqlalchemy

    return uow.session.execute(sqlalchemy.text(sql))


def record_operation(env, uow, **fields):
    """RecordOperation.record を、業務の更新と同じ取引で呼ぶ。項目の名前は operation_log の列の名前。"""
    from growthnow_trial.adapter.persistence import SqlOperationLogRepository
    from growthnow_trial.application.audit_app import RecordOperation

    values = {"login_id_input": None, "institution_code": None, "result": "成功", "operation_detail": None,
              "client_address": None, **fields}
    RecordOperation(SqlOperationLogRepository(uow.session), env.clock).record(**values)


def run_job(env, job_id):
    """定時のジョブを差し替えた時計で 1 回動かす（python -m growthnow_trial.jobs と同じ処理）。終了コードを返す。"""
    from growthnow_trial.jobs import run

    return run(job_id, env.settings(), clock=env.clock)
