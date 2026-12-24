"""行の登録・更新・削除の共通の部品。履歴テーブルは同じ取引で HistoryWriter が書く(DP-12)。

表と列の名前はこのコードの中の固定の値だけを渡す(利用者の入力を名前にしない)。値は束縛で渡す。
"""
from __future__ import annotations

from sqlalchemy import text

from ...application.common import Actor, ConcurrencyConflict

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


def _where(key: dict) -> str:
    return " AND ".join(f"{name} = :k_{name}" for name in key)


def _key_params(key: dict) -> dict:
    return {f"k_{name}": value for name, value in key.items()}


class HistoryWriter:
    @staticmethod
    def write(session, table: str, operation: str, key: dict) -> None:
        if table in _NO_HISTORY or not has_table(session, f"{table}_history"):
            return
        names = ", ".join(columns_of(session, table))
        session.execute(text(
            f"INSERT INTO {table}_history (operation, {names}) "
            f"SELECT :operation, {names} FROM {table} WHERE {_where(key)}"),
            {"operation": operation, **_key_params(key)})


def insert_row(session, table: str, values: dict, actor: Actor, key: tuple[str, ...]) -> None:
    row = {**values, "created_by": actor.user_id, "created_program": actor.program,
           "updated_by": actor.user_id, "updated_program": actor.program}
    names = ", ".join(row)
    marks = ", ".join(f":{name}" for name in row)
    session.execute(text(f"INSERT INTO {table} ({names}) VALUES ({marks})"), row)
    HistoryWriter.write(session, table, INSERT_OP, {name: values[name] for name in key})


def update_row(session, table: str, key: dict, values: dict, actor: Actor, *, expected_version: int | None = None,
               bump: bool = True) -> int:
    """更新して版を返す。expected_version があれば版の同じ行だけを直す(DP-03)。"""
    sets = [f"{name} = :{name}" for name in values]
    sets += ["updated_at = now()", "updated_by = :updated_by", "updated_program = :updated_program"]
    if bump:
        sets.append("version = version + 1")
    condition = _where(key)
    params = {**values, **_key_params(key), "updated_by": actor.user_id, "updated_program": actor.program}
    if expected_version is not None:
        condition += " AND version = :expected_version"
        params["expected_version"] = expected_version
    result = session.execute(
        text(f"UPDATE {table} SET {', '.join(sets)} WHERE {condition} RETURNING version"), params).first()
    if result is None:
        raise ConcurrencyConflict()
    HistoryWriter.write(session, table, UPDATE_OP, {**key, **{k: v for k, v in values.items() if k in key}})
    return result[0]


def delete_row(session, table: str, key: dict) -> None:
    HistoryWriter.write(session, table, DELETE_OP, key)
    session.execute(text(f"DELETE FROM {table} WHERE {_where(key)}"), _key_params(key))
