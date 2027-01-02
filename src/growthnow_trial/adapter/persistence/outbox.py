"""送信待ちの表(EN-046)への追加(DP-06)。送るのは連携のワーカーで、ここは行を作るだけ。"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import text

from ...application.common import Actor


class OutboxTable:
    def __init__(self, session):
        self.session = session

    def add(self, channel: str, source_key: str, *, at: dt.datetime, actor: Actor) -> bool:
        """待ちの行を足す。送るキーは「連携:元データ」(100 字まで)。同じキーの行があれば足さずに False。"""
        result = self.session.execute(
            text(
                "INSERT INTO outbound_queue (channel, attempt_count, idempotency_key, source_key, status, "
                "next_attempt_at, created_by, created_program, updated_by, updated_program) "
                "VALUES (:channel, 0, :key, :source, '待ち', :at, :by, :program, :by, :program) "
                "ON CONFLICT (idempotency_key) DO NOTHING RETURNING queue_id"
            ),
            {
                "channel": channel,
                "key": f"{channel}:{source_key}",
                "source": source_key,
                "at": at,
                "by": actor.user_id,
                "program": actor.program,
            },
        )
        return result.first() is not None
