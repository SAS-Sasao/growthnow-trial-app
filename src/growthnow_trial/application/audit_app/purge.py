"""保存期間超過データ削除(BT-14)のうち、いまある表(受付記録・セッション・操作記録)の分。

受注・請求などの業務の表は後の feature で足す。
- 受付記録とセッション: 毎日、期限を過ぎた行を消す
- 操作記録(5 年): 毎日の回では消さない。1 月の回は件数を出すだけで、承認の後に人が起動する削除の回
  (delete_retained)だけが、操作記録の削除だけの DB の利用者で消す(DC-126・DC-191)
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from ...domain.audit import retention_limit
from ..common import JST, Clock

BATCH_SIZE = 10_000


class PurgeStore(Protocol):
    """1 回の呼び出しが 1 つの取引。消した件数を返す。"""

    def delete_expired_receipts(self, now, limit: int) -> int: ...

    def delete_expired_sessions(self, now, limit: int) -> int: ...

    def count_operation_logs_before(self, before) -> int: ...

    def delete_operation_logs_before(self, before, limit: int) -> int: ...


class PurgeExpiredData:
    def __init__(self, store: PurgeStore, clock: Clock):
        self.store = store
        self.clock = clock

    def run(self, *, delete_retained: bool = False) -> tuple[int, str]:
        """(処理件数, 結果内容)。"""
        now = self.clock()
        receipts = self._drain(lambda: self.store.delete_expired_receipts(now, BATCH_SIZE))
        sessions = self._drain(lambda: self.store.delete_expired_sessions(now, BATCH_SIZE))
        total = receipts + sessions
        detail = [f"受付記録 {receipts} 件を削除", f"セッション {sessions} 件を削除"]
        before = retention_limit(now)
        if delete_retained:
            logs = self._drain(lambda: self.store.delete_operation_logs_before(before, BATCH_SIZE))
            total += logs
            detail.append(f"操作記録 {logs} 件を削除")
        elif now.astimezone(JST).month == 1:
            kept = self.store.count_operation_logs_before(before)
            detail.append(f"保存期間を過ぎた操作記録 {kept} 件（消さずに残した）")
        return total, "・".join(detail)

    @staticmethod
    def _drain(delete: Callable[[], int]) -> int:
        total = 0
        while True:
            count = delete()
            total += count
            if count < BATCH_SIZE:
                return total
