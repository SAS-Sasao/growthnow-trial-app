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


def fail_commit(db):
    """認証の仕組みへ頼んだ後のコミットだけを失敗させる（管理の操作は操作記録を足す。ログインの後に呼ぶ）。"""
    db.fail_commit_on("operation_log")


def heal_commit(db):
    db.execute("DROP FUNCTION IF EXISTS test_fail_commit() CASCADE")


def disabled(env, login_id, code):
    """認証の仕組みの側で止まっているか。"""
    return env.spy._inner.authenticate(login_id, code).disabled


def test_停止のコミットが失敗したら認証の側は止まったままでやり直すとそろう(env, db):
    user = hospital(env)
    api = admin_api(env)
    body = {"version": 1, "suspended_on": "2027-10-01"}
    fail_commit(db)

    response = api.post(user_path(user.user_id, "suspend"), json=body)

    assert_error(response, 500, "INTERNAL_ERROR")
    assert (db.user(user.user_id)["user_status"], db.user(user.user_id)["version"]) == ("利用中", 1)
    assert disabled(env, user.login_id, user.code), "認証の側の停止が戻された"
    heal_commit(db)
    assert_ok(api.post(user_path(user.user_id, "suspend"), json=body))
    assert db.user(user.user_id)["user_status"] == "停止"
    assert disabled(env, user.login_id, user.code)


def test_再開のコミットが失敗したら認証の側は使えるままでやり直すとそろう(env, db):
    user = hospital(env)
    api = admin_api(env)
    assert_ok(api.post(user_path(user.user_id, "suspend"), json={"version": 1, "suspended_on": "2027-10-01"}))
    fail_commit(db)

    response = api.post(user_path(user.user_id, "resume"), json={"version": 2})

    assert_error(response, 500, "INTERNAL_ERROR")
    assert (db.user(user.user_id)["user_status"], db.user(user.user_id)["version"]) == ("停止", 2)
    assert not disabled(env, user.login_id, user.code), "認証の側の再開が戻された"
    heal_commit(db)
    assert_ok(api.post(user_path(user.user_id, "resume"), json={"version": 2}))
    assert db.user(user.user_id)["user_status"] == "利用中"
    assert not disabled(env, user.login_id, user.code)
    assert_ok(env.local_login(env.client(user.user_type), user.login_id, user.code))


def test_ログインIDの変更のコミットが失敗したら認証の側は新しいIDのままでやり直すとそろう(env, db):
    user = hospital(env)
    api = admin_api(env)
    new_login_id = "atarashii@example.test"
    body = {"version": 1, "login_id": new_login_id}
    fail_commit(db)

    response = api.put(user_path(user.user_id), json=body)

    assert_error(response, 500, "INTERNAL_ERROR")
    assert (db.user(user.user_id)["login_id"], db.user(user.user_id)["version"]) == (user.login_id, 1)
    provider = env.spy._inner
    assert provider._exists(provider._read(), new_login_id), "認証の側のログイン ID が戻された"
    assert not provider._exists(provider._read(), user.login_id)
    heal_commit(db)
    assert_ok(api.put(user_path(user.user_id), json=body))
    assert db.user(user.user_id)["login_id"] == new_login_id
    assert_ok(env.local_login(env.client(user.user_type), new_login_id, user.code))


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
