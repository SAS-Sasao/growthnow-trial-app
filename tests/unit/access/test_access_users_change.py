"""FN-042 利用者の管理の変更と役割の割り当て（API-089・090。specs/unit/sales/FN-042.yaml）。"""
from __future__ import annotations

import datetime as dt

from support import assert_error, assert_ok, user_path

INTERNAL = "システムの中で誤りが起きました。時間をおいてもう一度操作してください"
ACCOUNT_METHODS = ("create_account", "change_login_id", "change_email", "disable_account", "enable_account",
                   "delete_account")


def setup(env, login_id, roles, **kwargs):
    """情報システム部と対象の利用者を足し、情報システム部でログインする。(対象, 呼び出し口)。"""
    admin = env.add_user("it01", ["IT_ADMIN"])
    user = env.add_user(login_id, roles, **kwargs)
    return user, env.login(admin)


def u0001(env, **kwargs):
    return setup(env, "user01@example.invalid", ["SALES_ADMIN"], user_id="U0001", **kwargs)


def jimu01(env, **kwargs):
    kwargs.setdefault("version", 2)
    return setup(env, "jimu01", ["SALES_ADMIN"], **kwargs)


def byoin01(env, **kwargs):
    kwargs.setdefault("version", 3)
    return setup(env, "byoin01@example.test", ["HOSPITAL_ORDER"], **kwargs)


def employee_of(db, user):
    return db.one("SELECT * FROM employee WHERE employee_no = %s", [user.employee_no])


def contact_of(db, user):
    return db.one("SELECT * FROM medical_institution_contact WHERE contact_no = %s", [user.contact_no])


def test_UT_773_使われているログインIDへの変更は409(env, db):
    env.add_user("user02@example.invalid", ["SALES_ADMIN"], user_id="U0002")
    _, api = u0001(env)
    response = api.put(user_path("U0001"), json={"version": 1, "login_id": "user02@example.invalid"})
    assert_error(response, 409, "DUPLICATE_KEY")
    assert db.user("U0001")["login_id"] == "user01@example.invalid"


def test_UT_774_版の違う変更は409(env, db):
    _, api = u0001(env, version=6)
    response = api.put(user_path("U0001"), json={"version": 5, "login_id": "user01b@example.invalid"})
    assert_error(response, 409, "VERSION_CONFLICT")
    assert db.user("U0001")["version"] == 6


def test_UT_775_区分に合わない役割は足せない(env, db):
    _, api = setup(env, "byoin01@example.test", ["HOSPITAL_ORDER"], user_id="U0101")
    response = api.put(user_path("U0101", "roles"),
                       json={"version": 1, "role_codes": ["HOSPITAL_ORDER", "SALES_ADMIN"]})
    assert_error(response, 422, "ROLE_NOT_ALLOWED", "この利用者には付けられない役割です")
    assert db.roles_of("U0101") == ["HOSPITAL_ORDER"]


def test_UT_776_版の違う役割の割り当ては409(env, db):
    _, api = u0001(env, version=7)
    response = api.put(user_path("U0001", "roles"),
                       json={"version": 6, "role_codes": ["SALES_ADMIN", "ACCOUNTING"]})
    assert_error(response, 409, "VERSION_CONFLICT")
    assert db.roles_of("U0001") == ["SALES_ADMIN"]


def test_UT_960_変更で操作記録を書けないと戻す(env, db):
    _, api = u0001(env, version=4)
    db.break_operation_log()
    response = api.put(user_path("U0001"), json={"version": 4, "login_id": "user01b@example.invalid"})
    assert_error(response, 500, "OPERATION_LOG_FAILED")
    row = db.user("U0001")
    assert (row["login_id"], row["version"]) == ("user01@example.invalid", 4)


def test_UT_961_役割の割り当てで操作記録を書けないと戻す(env, db):
    _, api = u0001(env, version=4)
    db.break_operation_log()
    response = api.put(user_path("U0001", "roles"),
                       json={"version": 4, "role_codes": ["SALES_ADMIN", "ACCOUNTING"]})
    assert_error(response, 500, "OPERATION_LOG_FAILED")
    assert db.roles_of("U0001") == ["SALES_ADMIN"]
    assert db.user("U0001")["version"] == 4


def test_UT_1473_役割の割り当てはセッションを消す(env, db):
    user, api = u0001(env, version=4)
    env.login(user)
    env.login(user)
    assert len(db.sessions("U0001")) == 2
    assert_ok(api.put(user_path("U0001", "roles"), json={"version": 4, "role_codes": ["ACCOUNTING"]}))
    assert db.roles_of("U0001") == ["ACCOUNTING"]
    assert db.user("U0001")["version"] == 5
    assert db.sessions("U0001") == []


def test_UT_1504_change_login_idの失敗は全部戻す(env, db):
    user, api = byoin01(env, version=4)
    env.spy.fail("change_login_id")
    response = api.put(user_path(user.user_id), json={"version": 4, "login_id": "byoin01b@example.test"})
    assert_error(response, 500, "INTERNAL_ERROR", INTERNAL)
    row = db.user(user.user_id)
    assert (row["login_id"], row["version"]) == ("byoin01@example.test", 4)


def test_UT_1511_担当者の項目の変更は認証の仕組みを呼ばない(env, db):
    user, api = byoin01(env)
    env.login(user)
    logged = db.count("operation_log")
    called = len(env.spy.calls)
    response = api.put(user_path(user.user_id), json={"version": 3, "contact": {
        "contact_name": "架空 花子", "department_name": "用度課", "invoice_recipient": True}})
    assert_ok(response)
    row = contact_of(db, user)
    assert (row["contact_name"], row["department_name"], row["invoice_recipient"]) == ("架空 花子", "用度課", True)
    assert db.user(user.user_id)["version"] == 4
    assert db.count("operation_log") == logged + 1
    assert [n for n, _, _ in env.spy.calls[called:] if n in ACCOUNT_METHODS] == []
    assert len(db.sessions(user.user_id)) == 1


def test_UT_1512_メールアドレスの変更は前のアドレスへ知らせる(env, db):
    user, api = byoin01(env, email="old@example.test")
    mails = len(env.mails())
    assert_ok(api.put(user_path(user.user_id), json={"version": 3, "contact": {"email": "new@example.test"}}))
    assert contact_of(db, user)["email"] == "new@example.test"
    assert db.user(user.user_id)["version"] == 4
    assert len(env.spy.called("change_email")) == 1
    sent = env.mails()[mails:]
    assert len(sent) == 1
    assert "old@example.test" in sent[0]


def test_UT_1515_change_emailの失敗は全部戻す(env, db):
    user, api = byoin01(env)
    before = contact_of(db, user)["email"]
    mails = len(env.mails())
    env.spy.fail("change_email")
    response = api.put(user_path(user.user_id), json={"version": 3, "contact": {"email": "new@example.test"}})
    assert_error(response, 500, "INTERNAL_ERROR", INTERNAL)
    assert contact_of(db, user)["email"] == before
    assert db.user(user.user_id)["version"] == 3
    assert len(env.mails()) == mails


def test_UT_1516_所属営業所の変更はセッションを消す(env, db):
    user, api = jimu01(env, office="S01")
    env.login(user)
    env.login(user)
    assert_ok(api.put(user_path(user.user_id), json={"version": 2, "employee": {"office_code": "S02"}}))
    assert employee_of(db, user)["office_code"] == "S02"
    assert db.user(user.user_id)["version"] == 3
    assert db.sessions(user.user_id) == []


def test_UT_1517_氏名の変更はセッションを残す(env, db):
    user, api = jimu01(env)
    env.login(user)
    env.login(user)
    assert_ok(api.put(user_path(user.user_id), json={"version": 2, "employee": {"employee_name": "架空 次郎"}}))
    assert employee_of(db, user)["employee_name"] == "架空 次郎"
    assert db.user(user.user_id)["version"] == 3
    assert len(db.sessions(user.user_id)) == 2


def test_UT_1518_無い営業所への変更は422(env, db):
    user, api = jimu01(env)
    env.login(user)
    response = api.put(user_path(user.user_id), json={"version": 2, "employee": {"office_code": "S999"}})
    assert_error(response, 422, "MASTER_NOT_FOUND", "マスタに無いコードです")
    assert db.user(user.user_id)["version"] == 2
    assert len(db.sessions(user.user_id)) == 1


def test_UT_1519_担当者の利用者に社員の項目は400(env, db):
    user, api = byoin01(env)
    before = (db.user(user.user_id), contact_of(db, user), db.count("employee"))
    response = api.put(user_path(user.user_id), json={"version": 3, "employee": {"employee_name": "架空 次郎"}})
    assert_error(response, 400, "VALIDATION_ERROR")
    assert (db.user(user.user_id), contact_of(db, user), db.count("employee")) == before


def test_UT_1520_社員の利用者に担当者の項目は400(env, db):
    user, api = jimu01(env)
    before = (db.user(user.user_id), employee_of(db, user), db.count("medical_institution_contact"))
    response = api.put(user_path(user.user_id), json={"version": 2, "contact": {"department_name": "用度課"}})
    assert_error(response, 400, "VALIDATION_ERROR")
    assert (db.user(user.user_id), employee_of(db, user), db.count("medical_institution_contact")) == before


def test_UT_1540_退職は利用者を停止してセッションを消す(env, db):
    user, api = jimu01(env)
    env.login(user)
    env.login(user)
    assert_ok(api.put(user_path(user.user_id), json={
        "version": 2, "employee": {"employment_status": "退職", "retired_on": "2027-10-31"}}))
    row = employee_of(db, user)
    assert (row["employment_status"], row["retired_on"]) == ("退職", dt.date(2027, 10, 31))
    assert db.user(user.user_id)["user_status"] == "停止"
    assert db.sessions(user.user_id) == []


def test_UT_1541_退職日の無い退職は400(env, db):
    user, api = jimu01(env)
    response = api.put(user_path(user.user_id), json={"version": 2, "employee": {"employment_status": "退職"}})
    assert_error(response, 400, "VALIDATION_ERROR")
    assert employee_of(db, user)["employment_status"] == "在籍"
    assert db.user(user.user_id)["user_status"] == "利用中"


def test_UT_1542_担当外は請求書受取を外して停止する(env, db):
    user, api = byoin01(env, invoice_recipient=True)
    env.login(user)
    assert_ok(api.put(user_path(user.user_id), json={"version": 3, "contact": {"contact_status": "担当外"}}))
    row = contact_of(db, user)
    assert (row["contact_status"], row["invoice_recipient"]) == ("担当外", False)
    assert db.user(user.user_id)["user_status"] == "停止"
    assert db.sessions(user.user_id) == []
