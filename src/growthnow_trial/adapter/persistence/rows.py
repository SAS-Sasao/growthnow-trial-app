"""行の登録・更新・削除の共通の部品。履歴テーブルは同じ取引で HistoryWriter が書く(DP-12)。

表と列の名前はこのコードの中の固定の値だけを渡す(利用者の入力を名前にしない)。値は束縛で渡す。
"""

from __future__ import annotations

from sqlalchemy import text

from ...application.common import Actor
from .history import DELETE_OP, INSERT_OP, UPDATE_OP, HistoryWriter
from .query import identifier, key_condition, key_params
from .versions import OptimisticVersionGuard


def insert_row(session, table: str, values: dict, actor: Actor, key: tuple[str, ...]) -> None:
    row = {
        **values,
        "created_by": actor.user_id,
        "created_program": actor.program,
        "updated_by": actor.user_id,
        "updated_program": actor.program,
    }
    names = ", ".join(identifier(name) for name in row)
    marks = ", ".join(f":{name}" for name in row)
    session.execute(text(f"INSERT INTO {identifier(table)} ({names}) VALUES ({marks})"), row)
    HistoryWriter.write(session, table, INSERT_OP, {name: values[name] for name in key})


def update_row(
    session,
    table: str,
    key: dict,
    values: dict,
    actor: Actor,
    *,
    expected_version: int | None = None,
    bump: bool = True,
) -> int:
    """更新して版を返す。expected_version があれば版の同じ行だけを直す(DP-03)。"""
    version = OptimisticVersionGuard.update(
        session, table, key, values, actor, expected_version=expected_version, bump=bump
    )
    HistoryWriter.write(session, table, UPDATE_OP, {**key, **{k: v for k, v in values.items() if k in key}})
    return version


def delete_row(session, table: str, key: dict) -> None:
    HistoryWriter.write(session, table, DELETE_OP, key)
    session.execute(text(f"DELETE FROM {identifier(table)} WHERE {key_condition(key)}"), key_params(key))
