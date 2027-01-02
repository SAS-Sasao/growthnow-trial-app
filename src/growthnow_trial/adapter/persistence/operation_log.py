"""操作記録(SqlOperationLogRepository)。足すだけで直さない。"""

from __future__ import annotations

import dataclasses

from sqlalchemy import text

from ...application.audit_app.search import LOG_SORT_KEYS, LogCriteria
from ...domain.access import BATCH_USER_ID
from ...domain.audit import OperationLog

_ITEMS = (
    "log_no, operated_at, user_id, login_id_input, operation_type, result, function_id, target_table, "
    "target_key, operation_detail, client_address"
)
# 利用者の氏名(社員か医療機関担当者)とログイン ID。利用者 ID が空の行では両方とも空(DC-208)
_WITH_USER = (
    "SELECT l.*, u.login_id, coalesce(c.contact_name, e.employee_name) AS display_name FROM ({logs}) l "
    "LEFT JOIN app_user u ON u.user_id = l.user_id "
    "LEFT JOIN employee e ON e.employee_no = u.employee_no "
    "LEFT JOIN medical_institution_contact c ON c.contact_no = u.contact_no ORDER BY {order}"
)


class SqlOperationLogRepository:
    def __init__(self, session):
        self.session = session

    def add(self, log: OperationLog) -> None:
        values = dataclasses.asdict(log)
        writer = log.user_id or BATCH_USER_ID
        values.update(
            created_by=writer, created_program=log.function_id, updated_by=writer, updated_program=log.function_id
        )
        names = ", ".join(values)
        marks = ", ".join(f":{name}" for name in values)
        self.session.execute(text(f"INSERT INTO operation_log ({names}) VALUES ({marks})"), values)

    def count(self, criteria: LogCriteria) -> int:
        where, params = self._conditions(criteria)
        return self.session.execute(text("SELECT count(*) FROM operation_log" + where), params).scalar()

    def search(self, criteria: LogCriteria, *, limit: int | None, offset: int) -> list[dict]:
        where, params = self._conditions(criteria)
        keys = [(name, "DESC" if desc else "ASC") for name, desc in criteria.sort if name in LOG_SORT_KEYS] or [
            ("operated_at", "DESC")
        ]
        keys.append(("log_no", "DESC"))
        sql = f"SELECT {_ITEMS} FROM operation_log{where} ORDER BY {', '.join(f'{n} {d}' for n, d in keys)}"
        if limit is not None:
            sql += " LIMIT :limit OFFSET :offset"
            params.update(limit=limit, offset=offset)
        # 並びとページは操作記録の表だけで決めてから、利用者を足す(結合の後も同じ並びにする)
        sql = _WITH_USER.format(logs=sql, order=", ".join(f"l.{n} {d}" for n, d in keys))
        return [dict(row) for row in self.session.execute(text(sql), params).mappings()]

    def entity_names(self) -> dict[str, str]:
        """テーブルの物理名 → エンティティの名前。名前はエンティティの定義から作った表の注釈(COMMENT ON TABLE)を読む。"""
        sql = (
            "SELECT relname, obj_description(oid, 'pg_class') AS name FROM pg_class "
            "WHERE relkind IN ('r', 'p') AND pg_table_is_visible(oid)"
        )
        return {row["relname"]: row["name"] for row in self.session.execute(text(sql)).mappings() if row["name"]}

    @staticmethod
    def _conditions(criteria: LogCriteria) -> tuple[str, dict]:
        parts, params = [], {}
        conditions = (
            ("operated_at_from", "operated_at >= :operated_at_from"),
            ("operated_at_to", "operated_at <= :operated_at_to"),
            ("user_id", "user_id = :user_id"),
            ("function_id", "function_id = :function_id"),
            ("target_table", "target_table = :target_table"),
            ("target_key", "target_key = :target_key"),
            ("client_address", "client_address = :client_address"),
            ("result", "result = :result"),
        )
        for name, condition in conditions:
            value = getattr(criteria, name)
            if value:
                parts.append(condition)
                params[name] = value
        if criteria.operation_types:
            parts.append("operation_type = ANY(:operation_types)")
            params["operation_types"] = list(criteria.operation_types)
        return (" WHERE " + " AND ".join(parts)) if parts else "", params
