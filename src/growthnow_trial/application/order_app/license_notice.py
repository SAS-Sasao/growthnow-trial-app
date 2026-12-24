"""販売許可期限通知(BT-10)。送信待ちの行を作るまで(送るのは連携のワーカー)。"""
from __future__ import annotations

import logging
from collections.abc import Callable

from ...domain.order import expired_first, notice_limit
from ..common import Actor, Clock, JobLockPort, business_date

log = logging.getLogger("growthnow_trial.jobs")

JOB_ID = "BT-10"


class NotifyExpiringLicenses:
    def __init__(self, uow_factory: Callable, journal, lock: JobLockPort, clock: Clock):
        self.uow_factory = uow_factory
        self.journal = journal
        self.lock = lock
        self.clock = clock

    def run(self) -> str:
        """実行状態を返す。"""
        with self.lock.hold(JOB_ID) as got:
            if not got:
                row = self.journal.start(JOB_ID, "定時", self.clock(), "見送り")
                self.journal.finish(row, self.clock(), "見送り", 0, "前の回が動いているため見送った")
                return "見送り"
            row = self.journal.start(JOB_ID, "定時", self.clock(), "実行中")
            try:
                self._notify(row)
            except Exception as exc:  # noqa: BLE001  例外の文は値を含みうるので、種類だけを残す
                log.error("ジョブが失敗した（%s %s）", JOB_ID, type(exc).__name__)
                self.journal.finish(row, self.clock(), "異常終了", 0, type(exc).__name__)
                return "異常終了"
            return "正常終了"

    def _notify(self, job_run_id: int) -> None:
        """送信待ちの行とジョブ記録の終わりを 1 つの取引にする。"""
        now = self.clock()
        today = business_date(now)
        year, week, _ = today.isocalendar()
        actor = Actor("BATCH", JOB_ID)
        with self.uow_factory() as uow:
            licenses = expired_first(uow.licenses.latest_expiring(notice_limit(today), None))
            recipients: list[str] = []
            unreachable: set[str] = set()
            if licenses:
                reps = uow.licenses.user_ids_of_employees({x.sales_rep_no for x in licenses if x.sales_rep_no})
                recipients = [*uow.licenses.sales_admin_user_ids(), *sorted(reps.values())]
                unreachable = {x.institution_code for x in licenses if x.sales_rep_no not in reps}
            # 宛先ごとに 1 行。同じ週に流し直しても、同じ鍵の行があるので足さない
            for user_id in dict.fromkeys(recipients):
                uow.outbox.add("メール", f"販売許可期限:{year}-W{week:02d}:{user_id}", at=now, actor=actor)
            detail = f"知らせた販売許可 {len(licenses)} 件"
            if unreachable:
                detail += f"・担当の営業へ送れない医療機関 {len(unreachable)} 件（営業事務の一覧に担当なし）"
            count = len({x.institution_code for x in licenses})
            uow.licenses.finish_job(job_run_id, self.clock(), "正常終了", count, detail)
