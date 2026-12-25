"""販売許可期限通知(BT-10)。送信待ちの行を作るまで(送るのは連携のワーカー)。"""
from __future__ import annotations

from collections.abc import Callable

from ...domain.access_codes import BATCH_USER_ID
from ...domain.order import expired_first, notice_limit
from ..common import Actor, Clock, JobLockPort, business_date
from ..common.job_run import DONE, run_job

JOB_ID = "BT-10"


class NotifyExpiringLicenses:
    def __init__(self, uow_factory: Callable, journal, lock: JobLockPort, clock: Clock):
        self.uow_factory = uow_factory
        self.journal = journal
        self.lock = lock
        self.clock = clock

    def run(self) -> str:
        """実行状態を返す。"""
        return run_job(JOB_ID, lock=self.lock, journal=self.journal, clock=self.clock, trigger="定時",
                       work=self._notify)

    def _notify(self, job_run_id: int) -> None:
        """送信待ちの行とジョブ記録の終わりを 1 つの取引にする。"""
        now = self.clock()
        today = business_date(now)
        year, week, _ = today.isocalendar()
        actor = Actor(BATCH_USER_ID, JOB_ID)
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
            uow.licenses.finish_job(job_run_id, self.clock(), DONE, count, detail)
