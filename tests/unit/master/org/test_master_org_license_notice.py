"""FN-008 CheckSalesLicense.list_expiring と BT-10 の知らせ（UT-894・895・1013・1066・1067）。"""
from __future__ import annotations

import types

import pytest

import support
from master_org_support import (
    add_license, add_license_kinds, assert_mailed_to, expiring, menu_count, notice_mails, run_notice, user,
)

DAY = "2027-04-05"
A, B = "1000000001", "1000000002"


@pytest.fixture
def people(env, db):
    add_license_kinds(db)
    jimu = user(env, "jimu01", "SALES_ADMIN")
    eigyo = user(env, "eigyo01", "SALES")
    for code, name in ((A, "架空病院 1"), (B, "架空病院 2")):
        support.add_institution(db, code, name, sales_rep_no=eigyo.employee_no)
    return types.SimpleNamespace(jimu=jimu, eigyo=eigyo)


def listed(rows) -> list[str]:
    return [r.institution_code for r in rows]


def trade_statuses(db) -> set[str]:
    return {r["trade_status"] for r in db.all("SELECT trade_status FROM medical_institution")}


def test_UT_894_60日後と当日の2件を宛先ごとに知らせる(env, db, people):
    add_license(db, A, "2027-06-04")
    add_license(db, B, "2027-04-05")
    run_notice(env, DAY)
    assert_mailed_to(db, "jimu01", "eigyo01")
    assert sorted(listed(expiring(env, DAY))) == [A, B]
    assert sorted(listed(expiring(env, DAY, people.eigyo.employee_no))) == [A, B]
    assert trade_statuses(db) == {"取引中"}


def test_UT_895_61日後は載せない(env, db, people):
    add_license(db, A, "2027-06-05")
    run_notice(env, DAY)
    assert listed(expiring(env, DAY)) == []
    assert trade_statuses(db) == {"取引中"}


def test_UT_1013_期限切れを先に並べてメールとメニューに出す(env, db, people):
    add_license(db, A, "2027-05-31")
    add_license(db, B, "2027-03-31")
    run_notice(env, DAY)
    assert listed(expiring(env, DAY)) == [B, A]
    assert_mailed_to(db, "jimu01", "eigyo01")
    assert menu_count(env, people.jimu) == 2
    assert menu_count(env, people.eigyo) == 2
    assert trade_statuses(db) == {"取引中"}


def test_UT_1066_更新済の許可があれば載せずメールも作らない(env, db, people):
    add_license(db, A, "2027-03-31")
    add_license(db, A, "2032-03-31", valid_from="2026-04-01")
    run_notice(env, DAY)
    assert listed(expiring(env, DAY)) == []
    assert notice_mails(db) == []


def test_UT_1067_許可種別ごとの一番遅い有効期限で見る(env, db, people):
    add_license(db, A, "2027-03-31")
    add_license(db, A, "2032-03-31", valid_from="2026-04-01")
    add_license(db, A, "2027-05-31", kind="L002")
    run_notice(env, DAY)
    assert [(r.institution_code, r.license_type_code, r.valid_to.isoformat()) for r in expiring(env, DAY)] \
        == [(A, "L002", "2027-05-31")]
    assert_mailed_to(db, "jimu01", "eigyo01")
