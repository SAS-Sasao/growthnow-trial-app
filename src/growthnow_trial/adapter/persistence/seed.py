"""手元の見本データを主キーで足すか更新する(seed-local の書き込み)。履歴も書く。"""

from __future__ import annotations

from sqlalchemy import text

from ...application.access_app.ports import Actor
from .history import columns_of
from .rows import insert_row, update_row


class SqlSeedWriter:
    def __init__(self, session, actor: Actor):
        self.session = session
        self.actor = actor

    def columns(self, table: str) -> list[str]:
        return columns_of(self.session, table)

    def primary_key(self, table: str) -> tuple[str, ...]:
        rows = self.session.execute(
            text(
                "SELECT a.attname FROM pg_index i JOIN pg_attribute a ON a.attrelid = i.indrelid "
                "AND a.attnum = ANY(i.indkey) WHERE i.indrelid = to_regclass(:t) AND i.indisprimary "
                "ORDER BY array_position(i.indkey::int2[], a.attnum)"
            ),
            {"t": table},
        )
        return tuple(row[0] for row in rows)

    def upsert(self, table: str, row: dict) -> str:
        """'added'・'updated'・'same' のどれかを返す。row の値は CSV の文字列(空は None)。"""
        key = self.primary_key(table)
        where = " AND ".join(f"{name} = :{name}" for name in key)
        names = ", ".join(row)
        # 値は列の型に読ませてから比べる(文字列と日付・真偽の違いを「変更」と数えない)
        current = self.session.execute(
            text(f"SELECT {names} FROM {table} WHERE {where}"), {name: row[name] for name in key}
        ).first()
        if current is None:
            insert_row(self.session, table, row, self.actor, key)
            return "added"
        stored = [None if v is None else str(v).lower() if isinstance(v, bool) else str(v) for v in current]
        if stored == list(row.values()):
            return "same"
        values = {name: value for name, value in row.items() if name not in key}
        update_row(self.session, table, {name: row[name] for name in key}, values, self.actor)
        return "updated"
