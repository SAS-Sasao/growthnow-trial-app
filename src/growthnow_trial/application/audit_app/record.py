"""操作記録を 1 行足す(FN-043)。業務の更新と同じ取引の中で呼び、書けなければその操作を止める。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from ...domain.audit import SUCCESS, OperationLog
from ..common import BusinessError, Clock, UnitOfWork


class OperationLogRepository(Protocol):
    def add(self, log: OperationLog) -> None: ...

    def search(self, criteria, *, limit: int | None, offset: int) -> list[dict]: ...

    def count(self, criteria) -> int: ...

    def entity_names(self) -> dict[str, str]: ...


class AuditUnitOfWork(UnitOfWork, Protocol):
    operation_logs: OperationLogRepository

    def __enter__(self) -> "AuditUnitOfWork": ...


AuditUnitOfWorkFactory = Callable[[], AuditUnitOfWork]


class RecordOperation:
    def __init__(self, repository: OperationLogRepository, clock: Clock):
        self.repository = repository
        self.clock = clock

    def record(
        self,
        *,
        user_id,
        login_id_input=None,
        operation_type,
        function_id,
        target_table=None,
        target_key=None,
        institution_code=None,
        result=SUCCESS,
        operation_detail=None,
        client_address=None,
    ) -> None:
        log = OperationLog(
            user_id=user_id,
            login_id_input=login_id_input,
            operated_at=self.clock(),
            operation_type=operation_type,
            function_id=function_id,
            target_table=target_table,
            target_key=target_key,
            institution_code=institution_code,
            result=result,
            operation_detail=operation_detail,
            client_address=client_address,
        )
        try:
            self.repository.add(log)
        except Exception as exc:
            # 例外の文は SQL の値を含みうるので持ち出さない(呼び出し側は種類だけをログに出す)
            raise BusinessError("OPERATION_LOG_FAILED") from exc


def record_change(
    uow: AuditUnitOfWork,
    clock: Clock,
    *,
    actor_id: str,
    client_address: str | None,
    operation_type: str,
    function_id: str,
    table: str,
    key: str | None = None,
    detail: str | None = None,
    institution_code: str | None = None,
) -> None:
    """業務の処理の操作記録を、開いている取引に 1 行足す。"""
    RecordOperation(uow.operation_logs, clock).record(
        user_id=actor_id,
        client_address=client_address,
        operation_type=operation_type,
        function_id=function_id,
        target_table=table,
        target_key=key,
        operation_detail=detail,
        institution_code=institution_code,
    )
