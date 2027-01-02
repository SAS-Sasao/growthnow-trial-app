"""履歴の表({table}_history)へ写す(DP-12)。業務の更新と同じ取引で書く。"""

from __future__ import annotations

from sqlalchemy import text

from .query import identifier, key_condition, key_params

INSERT_OP, UPDATE_OP, DELETE_OP = "登録", "更新", "削除"
_columns: dict[str, list[str]] = {}
# 設計で履歴の表を持たないエンティティの表
_NO_HISTORY = frozenset(
    {
        "archived_shipment",
        "center_stock",
        "closing",
        "contract_price",
        "device_category",
        "idempotency_log",
        "interface_log",
        "invoice_detail",
        "invoice_tax",
        "job_log",
        "license_kind",
        "number_sequence",
        "operation_log",
        "outbound_queue",
        "sales_license",
        "session",
        "standard_price",
        "tax_type",
    }
)


class MissingHistoryTable(RuntimeError):
    """履歴を持つはずの表に履歴の表が無い。更新ごと戻す(DP-12)。"""


def columns_of(session, table: str) -> list[str]:
    if table in _columns:
        return _columns[table]
    rows = session.execute(
        text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = :t ORDER BY ordinal_position"
        ),
        {"t": table},
    )
    names = [row[0] for row in rows]
    if names:  # 表が無いときは覚えない(後で作られた表を読めるように)
        _columns[table] = names
    return names


def has_table(session, table: str) -> bool:
    return bool(columns_of(session, table))


class HistoryWriter:
    @staticmethod
    def write(session, table: str, operation: str, key: dict) -> None:
        """key に当たる今の行を写す。登録・更新は直した後に、削除は消す前に呼ぶ。"""
        if table in _NO_HISTORY:
            return
        if not has_table(session, f"{identifier(table)}_history"):
            raise MissingHistoryTable(table)
        names = ", ".join(columns_of(session, table))
        session.execute(
            text(
                f"INSERT INTO {table}_history (operation, {names}) "
                f"SELECT :operation, {names} FROM {table} WHERE {key_condition(key)}"
            ),
            {"operation": operation, **key_params(key)},
        )
