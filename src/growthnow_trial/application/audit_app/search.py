"""操作記録の照会(API-094。SC-23)。照会したことも記録する。"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from ...domain import audit
from ..common import SCREEN_LIMIT, Clock, check_result_limit
from .record import AuditUnitOfWorkFactory, RecordOperation

# 並び順に使えるキー(列の名前)
LOG_SORT_KEYS = ("log_no", "operated_at", "user_id", "operation_type", "function_id", "result")

CSV_LIMIT = 100_000
LIMIT_MESSAGE = "条件に合う操作記録が 1,000 件（CSV は 100,000 行）を超えました。条件を絞ってください"


@dataclass(frozen=True)
class LogCriteria:
    operated_at_from: dt.datetime | None = None
    operated_at_to: dt.datetime | None = None
    user_id: str | None = None
    operation_types: tuple[str, ...] = ()
    function_id: str | None = None
    target_table: str | None = None
    target_key: str | None = None
    client_address: str | None = None
    result: str | None = None
    sort: tuple[tuple[str, bool], ...] = (("operated_at", True), ("log_no", True))  # (列, 降順)


class SearchOperationLogs:
    def __init__(self, uow_factory: AuditUnitOfWorkFactory, clock: Clock):
        self.uow_factory = uow_factory
        self.clock = clock

    def search(
        self,
        criteria: LogCriteria,
        *,
        actor_id: str,
        client_address: str | None,
        page: int = 1,
        size: int = 50,
        as_csv: bool = False,
    ) -> tuple[list[dict], int]:
        with self.uow_factory() as uow:
            total = uow.operation_logs.count(criteria)
            check_result_limit(total, LIMIT_MESSAGE, limit=CSV_LIMIT if as_csv else SCREEN_LIMIT)
            rows = uow.operation_logs.search(
                criteria, limit=None if as_csv else size, offset=0 if as_csv else (page - 1) * size
            )
            if as_csv:
                # 人が読む CSV では、対象データをエンティティの名前で出す(DC-249)。定義に無い値は記録のまま
                names = uow.operation_logs.entity_names()
                rows = [{**row, "target_table": names.get(row["target_table"], row["target_table"])} for row in rows]
            RecordOperation(uow.operation_logs, self.clock).record(
                user_id=actor_id,
                operation_type=audit.OUTPUT if as_csv else audit.VIEW,
                function_id="FN-043",
                target_table="operation_log",
                operation_detail=f"{total} 件",
                client_address=client_address,
            )
        return rows, total
