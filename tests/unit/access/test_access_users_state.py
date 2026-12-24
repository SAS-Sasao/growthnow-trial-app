"""FN-042 利用者の管理の停止と再開（API-091・092。specs/unit/sales/FN-042.yaml）。"""
from __future__ import annotations

import datetime as dt

from support import assert_error, assert_ok, user_path

INTERNAL = "システムの中で誤りが起きました。時間をおいてもう一度操作してください"


def setup(env, login_id, roles, **kwargs):
    admin = env.add_user("it01", ["IT_ADMIN"])
    user = env.add_user(login_id, roles, **kwargs)
    return user, env.login(admin)


def suspend(api, user_id, version, on="2027-10-01"):
    return api.post(user_path(user_id, "suspend"), json={"version": version, "suspended_on": on})


def resume(api, user_id, version):
    return api.post(user_path(user_id, "resume"), json={"version": version})


def state(db, user_id):
    row = db.user(user_id)
    return row["user_status"], row["version"]


def test_UT_762_停止はセッションを消す(env, db):
    user, api = setup(env, "user01@example.invalid", ["SALES_ADMIN"], user_id="U0001", version=4)
    env.login(user)
    env.login(user)
    assert_ok(suspend(api, "U0001", 4, "2027-10-31"))
    assert state(db, "U0001") == ("停止", 5)
    assert db.user("U0001")["suspended_on"] == dt.date(2027, 10, 31)
    assert db.sessions("U0001") == []


def test_UT_763_再開(env, db):
    _, api = setup(env, "user01@example.invalid", ["SALES_ADMIN"], user_id="U0001", status="停止",
                   suspended_on=dt.date(2027, 10, 31), version=5)
    assert_ok(resume(api, "U0001", 5))
    assert state(db, "U0001") == ("利用中", 6)


def test_UT_765_利用中の利用者の再開は何も変えない(env, db):
    _, api = setup(env, "user02@example.invalid", ["SALES_ADMIN"], user_id="U0002")
    assert_ok(resume(api, "U0002", 1))
    assert state(db, "U0002") == ("利用中", 1)
    assert db.user("U0002")["suspended_on"] is None


def test_UT_777_版の違う停止は409(env, db):
    _, api = setup(env, "user01@example.invalid", ["SALES_ADMIN"], user_id="U0001", version=8)
    assert_error(suspend(api, "U0001", 7), 409, "VERSION_CONFLICT")
    assert db.user("U0001")["user_status"] == "利用中"


def test_UT_778_版の違う再開は409(env, db):
    _, api = setup(env, "user10@example.invalid", ["SALES_ADMIN"], user_id="U0010", status="停止", version=3)
    assert_error(resume(api, "U0010", 2), 409, "VERSION_CONFLICT")
    assert db.user("U0010")["user_status"] == "停止"


def test_UT_962_停止で操作記録を書けないと戻す(env, db):
    user, api = setup(env, "user01@example.invalid", ["SALES_ADMIN"], user_id="U0001", version=8)
    env.login(user)
    env.login(user)
    db.break_operation_log()
    assert_error(suspend(api, "U0001", 8), 500, "OPERATION_LOG_FAILED")
    assert state(db, "U0001") == ("利用中", 8)
    assert len(db.sessions("U0001")) == 2


def test_UT_963_再開で操作記録を書けないと戻す(env, db):
    _, api = setup(env, "user10@example.invalid", ["SALES_ADMIN"], user_id="U0010", status="停止", version=3)
    db.break_operation_log()
    assert_error(resume(api, "U0010", 3), 500, "OPERATION_LOG_FAILED")
    assert state(db, "U0010") == ("停止", 3)


def test_UT_1439_disable_accountの失敗は全部戻す(env, db):
    user, api = setup(env, "byoin01", ["HOSPITAL_ORDER"], version=4)
    env.login(user)
    env.spy.fail("disable_account")
    assert_error(suspend(api, user.user_id, 4), 500, "INTERNAL_ERROR", INTERNAL)
    assert state(db, user.user_id) == ("利用中", 4)
    assert len(db.sessions(user.user_id)) == 1


def test_UT_1505_enable_accountの失敗は全部戻す(env, db):
    user, api = setup(env, "byoin01", ["HOSPITAL_ORDER"], status="停止", version=5)
    env.spy.fail("enable_account")
    assert_error(resume(api, user.user_id, 5), 500, "INTERNAL_ERROR", INTERNAL)
    assert state(db, user.user_id) == ("停止", 5)


def test_UT_1543_退職した利用者は再開できない(env, db):
    user, api = setup(env, "jimu02", ["SALES_ADMIN"], status="停止", version=3, employment_status="退職",
                      retired_on=dt.date(2027, 9, 30))
    assert_error(resume(api, user.user_id, 3), 400, "VALIDATION_ERROR")
    assert state(db, user.user_id) == ("停止", 3)


def test_UT_1544_担当外の利用者は再開できない(env, db):
    user, api = setup(env, "byoin02", ["HOSPITAL_ORDER"], status="停止", version=3, contact_status="担当外")
    assert_error(resume(api, user.user_id, 3), 400, "VALIDATION_ERROR")
    assert state(db, user.user_id) == ("停止", 3)


def test_UT_1545_停止と再開は在籍状態を変えない(env, db):
    user, api = setup(env, "jimu01", ["SALES_ADMIN"], version=2)

    def employment():
        return db.scalar("SELECT employment_status FROM employee WHERE employee_no = %s", [user.employee_no])

    stopped = assert_ok(suspend(api, user.user_id, 2))
    assert db.user(user.user_id)["user_status"] == "停止"
    assert employment() == "在籍"
    assert_ok(resume(api, user.user_id, stopped["version"]))
    assert db.user(user.user_id)["user_status"] == "利用中"
    assert employment() == "在籍"


def test_UT_1546_停止中の利用者の停止は何も変えない(env, db):
    user, api = setup(env, "jimu03", ["SALES_ADMIN"], status="停止", suspended_on=dt.date(2027, 10, 1),
                      version=4)
    assert_ok(suspend(api, user.user_id, 4, "2027-10-20"))
    row = db.user(user.user_id)
    assert (row["user_status"], row["suspended_on"], row["version"]) == ("停止", dt.date(2027, 10, 1), 4)
