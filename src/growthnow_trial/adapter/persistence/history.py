"""履歴の表({table}_history)へ写す(DP-12)。業務の更新と同じ取引で書く。"""
from __future__ import annotations

from sqlalchemy import text

from .query import identifier, key_condition, key_params

INSERT_OP, UPDATE_OP, DELETE_OP = "登録", "更新", "削除"
_columns: dict[str, list[str]] = {}
_NO_HISTORY = frozenset({"session", "operation_log", "job_log", "idempotency_log"})


def columns_of(session, table: str) -> list[str]:
    if table in _columns:
        return _columns[table]
    rows = session.execute(text(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = 'public' AND table_name = :t ORDER BY ordinal_position"), {"t": table})
    names = [row[0] for row in rows]
    if names:  # 表が無いときは覚えない(後で作られた表を読めるように)
        _columns[table] = names
    return names


def has_table(session, table: str) -> bool:
    return bool(columns_of(session, table))


class HistoryWriter:
    @staticmethod
    def write(session, table: str, operation: str, key: dict) -> None:
        """key に当たる今の行を写す。登録・更新は直した後に、削除は消す前に呼ぶ。履歴の表が無ければ何もしない。"""
        if table in _NO_HISTORY or not has_table(session, f"{identifier(table)}_history"):
            return
        names = ", ".join(columns_of(session, table))
        session.execute(text(
            f"INSERT INTO {table}_history (operation, {names}) "
            f"SELECT :operation, {names} FROM {table} WHERE {key_condition(key)}"),
            {"operation": operation, **key_params(key)})
