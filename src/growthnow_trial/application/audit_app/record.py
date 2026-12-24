"""操作記録を 1 行足す(FN-043)。業務の更新と同じ取引の中で呼び、書けなければその操作を止める。"""
from __future__ import annotations

from typing import Protocol

from ...domain.audit import OperationLog
from ..common import BusinessError, Clock


class OperationLogRepository(Protocol):
    def add(self, log: OperationLog) -> None: ...

    def search(self, criteria, *, limit: int | None, offset: int) -> list[dict]: ...

    def count(self, criteria) -> int: ...


class RecordOperation:
    def __init__(self, repository: OperationLogRepository, clock: Clock):
        self.repository = repository
        self.clock = clock

    def record(self, *, user_id, login_id_input=None, operation_type, function_id, target_table=None,
               target_key=None, institution_code=None, result="成功", operation_detail=None,
               client_address=None) -> None:
        log = OperationLog(
            user_id=user_id, login_id_input=login_id_input, operated_at=self.clock(),
            operation_type=operation_type, function_id=function_id, target_table=target_table,
            target_key=target_key, institution_code=institution_code, result=result,
            operation_detail=operation_detail, client_address=client_address)
        try:
            self.repository.add(log)
        except Exception as exc:
            # 例外の文は SQL の値を含みうるので持ち出さない(呼び出し側は種類だけをログに出す)
            raise BusinessError("OPERATION_LOG_FAILED") from exc
