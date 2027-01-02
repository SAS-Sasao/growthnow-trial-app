"""楽観ロック(DP-03)。版の同じ行だけを直し、版に 1 を足す。"""

from __future__ import annotations

from sqlalchemy import text

from ...application.common import Actor, ConcurrencyConflict
from .query import identifier, key_condition, key_params


class OptimisticVersionGuard:
    @staticmethod
    def update(
        session,
        table: str,
        key: dict,
        values: dict,
        actor: Actor,
        *,
        expected_version: int | None = None,
        bump: bool = True,
    ) -> int:
        """更新して版を返す。0 件なら ConcurrencyConflict。履歴は書かないので、ふつうは rows.update_row を使う。"""
        sets = [f"{identifier(name)} = :{name}" for name in values]
        sets += ["updated_at = now()", "updated_by = :updated_by", "updated_program = :updated_program"]
        if bump:
            sets.append("version = version + 1")
        condition = key_condition(key)
        params = {**values, **key_params(key), "updated_by": actor.user_id, "updated_program": actor.program}
        if expected_version is not None:
            condition += " AND version = :expected_version"
            params["expected_version"] = expected_version
        result = session.execute(
            text(f"UPDATE {identifier(table)} SET {', '.join(sets)} WHERE {condition} RETURNING version"), params
        ).first()
        if result is None:
            raise ConcurrencyConflict()
        return result[0]
