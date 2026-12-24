"""操作記録(SqlOperationLogRepository)。足すだけで直さない。"""
from __future__ import annotations

import dataclasses

from sqlalchemy import text

from ...application.audit_app.search import LogCriteria
from ...domain.audit import OperationLog

_ITEMS = ("log_no, operated_at, user_id, login_id_input, operation_type, result, function_id, target_table, "
          "target_key, operation_detail, client_address")
SORT_KEYS = frozenset({"log_no", "operated_at", "user_id", "operation_type", "function_id", "result"})


class SqlOperationLogRepository:
    def __init__(self, session):
        self.session = session

    def add(self, log: OperationLog) -> None:
        values = dataclasses.asdict(log)
        writer = log.user_id or "BATCH"
        values.update(created_by=writer, created_program=log.function_id, updated_by=writer,
                      updated_program=log.function_id)
        names = ", ".join(values)
        marks = ", ".join(f":{name}" for name in values)
        self.session.execute(text(f"INSERT INTO operation_log ({names}) VALUES ({marks})"), values)

    def count(self, criteria: LogCriteria) -> int:
        where, params = self._conditions(criteria)
        return self.session.execute(text("SELECT count(*) FROM operation_log" + where), params).scalar()

    def search(self, criteria: LogCriteria, *, limit: int | None, offset: int) -> list[dict]:
        where, params = self._conditions(criteria)
        order = ", ".join(f"{name} {'DESC' if desc else 'ASC'}" for name, desc in criteria.sort
                          if name in SORT_KEYS) or "operated_at DESC"
        sql = f"SELECT {_ITEMS} FROM operation_log{where} ORDER BY {order}, log_no DESC"
        if limit is not None:
            sql += " LIMIT :limit OFFSET :offset"
            params.update(limit=limit, offset=offset)
        return [dict(row) for row in self.session.execute(text(sql), params).mappings()]

    @staticmethod
    def _conditions(criteria: LogCriteria) -> tuple[str, dict]:
        parts, params = [], {}
        conditions = (("operated_at_from", "operated_at >= :operated_at_from"),
                      ("operated_at_to", "operated_at <= :operated_at_to"),
                      ("user_id", "user_id = :user_id"), ("function_id", "function_id = :function_id"),
                      ("target_table", "target_table = :target_table"), ("target_key", "target_key = :target_key"),
                      ("client_address", "client_address = :client_address"), ("result", "result = :result"))
        for name, condition in conditions:
            value = getattr(criteria, name)
            if value:
                parts.append(condition)
                params[name] = value
        if criteria.operation_types:
            parts.append("operation_type = ANY(:operation_types)")
            params["operation_types"] = list(criteria.operation_types)
        return (" WHERE " + " AND ".join(parts)) if parts else "", params
