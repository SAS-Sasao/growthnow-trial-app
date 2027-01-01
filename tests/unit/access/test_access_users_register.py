"""FN-042 利用者の管理の登録（API-088。specs/unit/sales/FN-042.yaml）。"""
from __future__ import annotations

import re
import threading

from support import (assert_error, assert_ok, register_contact, register_employee)

INTERNAL = "システムの中で誤りが起きました。時間をおいてもう一度操作してください"
NO_MAIL = "メールアドレスが登録されていないため、案内を送れません"
USERS = "/api/internal/users"


def admin_api(env, **kwargs):
    return env.login(env.add_user("it01", ["IT_ADMIN"], **kwargs))


def counts(db):
    return {t: db.count(t) for t in ("app_user", "user_role", "employee", "medical_institution_contact")}


def account_calls(env):
    return env.spy.called("create_account")


def test_UT_770_同じログインIDは409(env, db):
    env.add_user("user01@example.invalid", ["SALES_ADMIN"])
    api = admin_api(env)
    before = db.count("app_user")
    response = api.post(USERS, json=register_employee("E000000019", "user01@example.invalid"))
    assert_error(response, 409, "DUPLICATE_KEY")
    assert db.count("app_user") == before


def test_UT_771_区分に合わない役割では登録しない(env, db):
    api = admin_api(env)
    before = counts(db)
    response = api.post(USERS, json=register_contact("byoin20@example.test", roles=["ACCOUNTING"]))
    assert_error(response, 422, "ROLE_NOT_ALLOWED", "この利用者には付けられない役割です")
    assert counts(db) == before


def test_UT_772_無い営業所は422(env, db):
    api = admin_api(env)
    before = counts(db)
    response = api.post(USERS, json=register_employee("E000000023", "user23@example.invalid", office="S999"))
    assert_error(response, 422, "MASTER_NOT_FOUND", "マスタに無いコードです")
    assert counts(db) == before
    assert db.count("employee", "employee_no = 'E000000023'") == 0


def test_UT_782_ログインIDが空は400(env, db):
    api = admin_api(env)
    before = db.count("app_user")
    response = api.post(USERS, json=register_employee("E000000020", ""))
    assert_error(response, 400, "VALIDATION_ERROR")
    assert db.count("app_user") == before


def test_UT_783_操作記録を書けないと登録を戻す(env, db):
    api = admin_api(env)
    before = counts(db)
    db.break_operation_log()
    response = api.post(USERS, json=register_employee("E000000021", "user21@example.invalid",
                                                      roles=["SALES_ADMIN", "ACCOUNTING"]))
    assert_error(response, 500, "OPERATION_LOG_FAILED")
    assert counts(db) == before


def test_UT_1438_コミットの失敗は認証のアカウントを消す(env, db):
    api = admin_api(env)
    before = db.count("app_user")
    db.fail_commit_on("app_user")
    response = api.post(USERS, json=register_contact("byoin09@example.test"))
    assert_error(response, 500, "INTERNAL_ERROR", INTERNAL)
    assert len(account_calls(env)) == 1
    assert len(env.spy.called("delete_account")) == 1
    assert db.count("app_user") == before


def test_UT_1478_多要素認証要否を付けた要求は登録しない(env, db):
    api = admin_api(env)
    before = counts(db)
    body = register_contact("byoin10@example.test")
    body["mfa_required"] = False
    response = api.post(USERS, json=body)
    assert_error(response, 400, "VALIDATION_ERROR")
    assert counts(db) == before
    assert account_calls(env) == []


def test_UT_1712_医療機関担当者の多要素認証要否はいつもはい(env, db):
    api = admin_api(env)
    created = assert_ok(api.post(USERS, json=register_contact("byoin12@example.test")), 201)
    assert db.user(created["user_id"])["mfa_required"] is True


def test_UT_1479_メールの無い医療機関担当者は登録しない(env, db):
    api = admin_api(env)
    before = counts(db)
    mails = len(env.mails())
    response = api.post(USERS, json=register_contact("byoin11", email=None))
    assert_error(response, 422, "MAIL_NOT_REGISTERED", NO_MAIL)
    assert counts(db) == before
    assert account_calls(env) == []
    assert len(env.mails()) == mails


def test_UT_1480_手元ではメールの無い社員は登録しない(env, db):
    api = admin_api(env)
    before = db.count("app_user")
    response = api.post(USERS, json=register_employee("E000000022", "user22@example.invalid", email=None))
    assert_error(response, 422, "MAIL_NOT_REGISTERED")
    assert db.count("app_user") == before
    assert account_calls(env) == []


def test_UT_1481_本番の社員の登録は認証のアカウントを作らない(env, db):
    admin = env.add_user("it01", ["IT_ADMIN"])
    env.use_cognito()
    api, logged_in = env.callback(admin)
    assert logged_in.status_code == 302, logged_in.text
    before = db.count("app_user")
    body = register_employee("E000000022", "user22@example.invalid", email=None)
    assert_ok(api.post(USERS, json=body), 201)
    assert db.count("app_user") == before + 1
    assert account_calls(env) == []
    assert env.spy.called("issue_temporary_password") == []
    assert env.mails() == []


def test_UT_1521_利用者IDと担当者番号はシステムが振る(env, db):
    api = admin_api(env)
    first = assert_ok(api.post(USERS, json=register_contact("byoin12@example.test")), 201)
    second = assert_ok(api.post(USERS, json=register_contact("byoin13@example.test")), 201)
    for created in (first, second):
        assert re.fullmatch(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", created["user_id"])
        assert re.fullmatch(r"P\d{11}", created["contact_no"])
    assert first["contact_no"] != second["contact_no"]
    assert first["user_id"] != second["user_id"]


def test_UT_1522_利用者のある社員番号は409で何も変えない(env, db):
    env.add_user("user01@example.invalid", ["SALES_ADMIN"], employee_no="E000000001", name="架空 一郎")
    api = admin_api(env)
    before = counts(db)
    employee = db.one("SELECT * FROM employee WHERE employee_no = 'E000000001'")
    users = db.all("SELECT * FROM app_user ORDER BY user_id")
    response = api.post(USERS, json=register_employee("E000000001", "other@example.invalid", name="架空 別人"))
    assert_error(response, 409, "DUPLICATE_KEY", "同じコードがもう登録されています")
    assert counts(db) == before
    assert db.one("SELECT * FROM employee WHERE employee_no = 'E000000001'") == employee
    assert db.all("SELECT * FROM app_user ORDER BY user_id") == users


def test_UT_1547_同じ社員番号の同時の登録は1件だけ(env, db):
    admin = env.add_user("it01", ["IT_ADMIN"])
    callers = [env.login(admin), env.login(admin)]
    barrier = threading.Barrier(2)
    results = [None, None]

    def register(i):
        body = register_employee("E000000030", f"user30-{i}@example.invalid")
        barrier.wait(timeout=10)
        results[i] = callers[i].post(USERS, json=body)

    threads = [threading.Thread(target=register, args=(i,)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)
    assert all(r is not None for r in results)
    assert sorted(r.status_code for r in results) == [201, 409], [r.text for r in results]
    loser = next(r for r in results if r.status_code == 409)
    assert_error(loser, 409, "DUPLICATE_KEY")
    assert db.count("employee", "employee_no = 'E000000030'") == 1
    assert db.count("app_user", "employee_no = 'E000000030'") == 1
