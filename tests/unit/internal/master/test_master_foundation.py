"""sales/master の共通の土台(排他・送信待ち・履歴・ジョブの鍵)。DB は tests/unit/access の fixture を使い回す。"""
from __future__ import annotations

import datetime as dt
import importlib.util
import pathlib
import sys

import pytest

from growthnow_trial.adapter.bootstrap.shared import Shared
from growthnow_trial.adapter.persistence import AdvisoryJobLock, RowLocker, job_lock_key, make_engine
from growthnow_trial.adapter.persistence.rows import insert_row, update_row
from growthnow_trial.application.common import Actor, ConcurrencyConflict, LockTimeout, changes_detail
from growthnow_trial.domain.master import OPEN_END, ValidityPeriod

ACCESS = pathlib.Path(__file__).resolve().parents[2] / "access"
sys.path.insert(0, str(ACCESS))
_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_master_foundation", ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)
access_db_name = _unit.access_db_name
db = _unit.db

AT = dt.datetime(2027, 4, 5, 7, tzinfo=dt.timezone(dt.timedelta(hours=9)))
ACTOR = Actor("BATCH", "TEST")


@pytest.fixture
def engine(db):
    name = db.one("SELECT current_database() AS name")["name"]
    built = make_engine(host=None, port=None, database=name, user=None, password=None)
    yield built
    built.dispose()


@pytest.fixture
def uow(engine):
    return Shared(engine, lambda: AT).uow_factory()


def test_送信待ちは同じ送るキーを二重に足さない(db, uow):
    with uow() as work:
        assert work.outbox.add("メール", "u1:2027-W14", at=AT, actor=ACTOR) is True
        assert work.outbox.add("メール", "u1:2027-W14", at=AT, actor=ACTOR) is False
    rows = db.all("SELECT * FROM outbound_queue")
    assert [(r["idempotency_key"], r["status"], r["attempt_count"]) for r in rows] == [
        ("メール:u1:2027-W14", "待ち", 0)]


def test_登録と更新は履歴に写し版が違えば衝突(db, uow):
    with uow() as work:
        insert_row(work.session, "sales_office",
                   {"office_code": "S09", "office_name": "架空第九営業所", "office_type": "営業所"}, ACTOR,
                   ("office_code",))
        assert update_row(work.session, "sales_office", {"office_code": "S09"}, {"office_name": "改称"}, ACTOR,
                          expected_version=1) == 2
    with pytest.raises(ConcurrencyConflict), uow() as work:
        update_row(work.session, "sales_office", {"office_code": "S09"}, {"office_name": "別"}, ACTOR,
                   expected_version=1)
    history = db.all("SELECT * FROM sales_office_history ORDER BY history_no")
    assert [(h["operation"], h["office_name"]) for h in history] == [("登録", "架空第九営業所"), ("更新", "改称")]


def test_行を5秒で取れなければLockTimeout(db, uow):
    db.execute("BEGIN")
    try:
        db.execute("SELECT * FROM sales_office WHERE office_code = 'S01' FOR UPDATE")
        with pytest.raises(LockTimeout), uow() as work:
            RowLocker.lock(work.session, "sales_office", {"office_code": "S01"})
    finally:
        db.execute("ROLLBACK")
    with uow() as work:
        assert RowLocker.lock(work.session, "sales_office", {"office_code": "S01"})["office_code"] == "S01"
        assert RowLocker.lock(work.session, "sales_office", {"office_code": "ZZZ"}) is None


def test_ジョブのロックは鍵を持たれていれば取れない(db, engine):
    key = job_lock_key("BT-14")
    db.execute("SELECT pg_advisory_lock(%s)", [key])
    try:
        with AdvisoryJobLock(engine).hold("BT-14") as got:
            assert got is False
    finally:
        db.execute("SELECT pg_advisory_unlock(%s)", [key])
    with AdvisoryJobLock(engine).hold("BT-14") as got:
        assert got is True


def test_有効期間の重なりと終わりなし():
    first = ValidityPeriod(dt.date(2027, 1, 1), dt.date(2027, 3, 31))
    open_ended = ValidityPeriod(dt.date(2027, 3, 31), None)
    assert first.overlaps(open_ended) and open_ended.overlaps(first)
    assert not first.overlaps(ValidityPeriod(dt.date(2027, 4, 1)))
    assert (open_ended.end, open_ended.shown_end) == (OPEN_END, None)
    with pytest.raises(ValueError):
        ValidityPeriod(dt.date(2027, 2, 1), dt.date(2027, 1, 31))


def test_操作内容は変えた項目の前後の値():
    assert changes_detail({"price": "単価", "note": "備考"}, {"price": "1100.00", "note": None},
                          {"price": "1050.00", "note": None}) == "単価 1100.00 → 1050.00"
