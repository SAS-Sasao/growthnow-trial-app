"""利用者の管理の変更と、入力の範囲の細部（API-086・088・089・091・094。openapi・SC-22・DC-178）。"""
from __future__ import annotations

import pytest

from review_fixtures import access_db_name, db, env  # noqa: F401  fixture

from password_support import clerk, hospital, it_admin
from support import assert_error, assert_ok, register_employee, user_path

USERS = "/api/internal/users"


def admin_api(env):
    """対象の利用者を足した後に呼ぶ（利用者を足すとアプリを組み直すので、先に作った呼び出し口は新しい利用者を知らない）。"""
    return env.login(it_admin(env))


def contact_row(db, contact_no):
    return db.one("SELECT * FROM medical_institution_contact WHERE contact_no = %s", [contact_no])


def employee_row(db, employee_no):
    return db.one("SELECT * FROM employee WHERE employee_no = %s", [employee_no])


def test_部署名は送らなければ変わらず空文字を送ると空になる(env, db):
    user = hospital(env)
    api = admin_api(env)
    db.execute("UPDATE medical_institution_contact SET department_name = '架空内科' WHERE contact_no = %s",
               [user.contact_no])
    assert_ok(api.put(user_path(user.user_id), json={"version": 1, "contact": {"contact_name": "架空 次郎"}}))
    assert contact_row(db, user.contact_no)["department_name"] == "架空内科"

    assert_ok(api.put(user_path(user.user_id), json={"version": 2, "contact": {"department_name": ""}}))

    assert contact_row(db, user.contact_no)["department_name"] in (None, "")


def test_社員のメールアドレスは送らなければ変わらず空文字を送ると空になる(env, db):
    user = clerk(env)
    api = admin_api(env)
    assert_ok(api.put(user_path(user.user_id), json={"version": 1, "employee": {"employee_name": "架空 次郎"}}))
    assert employee_row(db, user.employee_no)["email"] == user.email

    assert_ok(api.put(user_path(user.user_id), json={"version": 2, "employee": {"email": ""}}))

    assert employee_row(db, user.employee_no)["email"] in (None, "")


@pytest.mark.parametrize("maker, body", [
    (hospital, {"contact": {"contact_name": ""}}),
    (clerk, {"employee": {"employee_name": ""}}),
    (clerk, {"login_id": ""}),
], ids=["医療機関担当者の氏名", "社員の氏名", "ログインID"])
def test_必須の項目に空文字を送る利用者の変更は400で何も変えない(env, db, maker, body):
    user = maker(env)
    api = admin_api(env)

    response = api.put(user_path(user.user_id), json={"version": 1, **body})

    assert_error(response, 400, "VALIDATION_ERROR")
    assert db.user(user.user_id)["version"] == 1


def test_ログインIDと同時のメールの変更が失敗したら元のログインIDでログインできる(env, db):
    user = hospital(env)
    api = admin_api(env)
    mails = len(env.mails())
    env.spy.fail("change_email")

    response = api.put(user_path(user.user_id), json={
        "version": 1, "login_id": "atarashii@example.test", "contact": {"email": "new@example.test"}})

    assert_error(response, 500, "INTERNAL_ERROR")
    env.spy.heal()
    row = db.user(user.user_id)
    assert (row["login_id"], row["version"]) == (user.login_id, 1)
    assert contact_row(db, user.contact_no)["email"] == user.email
    assert len(env.mails()) == mails
    assert_ok(env.local_login(env.client(user.user_type), user.login_id, user.code))


def test_11字の社員番号の登録は400(env, db):
    api = admin_api(env)

    response = api.post(USERS, json=register_employee("E1234567890", "shin01"))

    assert_error(response, 400, "VALIDATION_ERROR")
    assert db.user_by_login("shin01") is None


@pytest.mark.parametrize("path, params", [
    (USERS, {"user_type": "バッチ"}),
    (USERS, {"user_status": "削除"}),
    ("/api/internal/operation-logs", {"operation_type": "削除"}),
    ("/api/internal/operation-logs", {"operation_type": "登録,削除"}),
    ("/api/internal/operation-logs", {"result": "失敗"}),
], ids=["利用者区分", "利用状態", "操作種別", "操作種別の一部", "結果"])
def test_検索条件の範囲外の区分は400(env, path, params):
    api = admin_api(env)

    response = api.get(path, params=params)

    assert_error(response, 400, "VALIDATION_ERROR")


def test_停止日が日本時間の今日より後なら400で利用者を止めない(env, db):
    env.clock.set("2027-10-01T00:30:00+09:00")  # 世界協定時ではまだ 9 月 30 日
    user = clerk(env)
    api = admin_api(env)

    response = api.post(user_path(user.user_id, "suspend"), json={"version": 1, "suspended_on": "2027-10-02"})

    assert_error(response, 400, "VALIDATION_ERROR")
    assert db.user(user.user_id)["user_status"] == "利用中"
    assert_ok(api.post(user_path(user.user_id, "suspend"), json={"version": 1, "suspended_on": "2027-10-01"}))
