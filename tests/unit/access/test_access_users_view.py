"""FN-042 利用者の管理の検索と照会（API-086・087。specs/unit/sales/FN-042.yaml）。"""
from __future__ import annotations

from support import assert_error, assert_ok, ts, user_path

USERS = "/api/internal/users"
ACTIVE = {"user_status": "利用中"}


def admin(env):
    user = env.add_user("it01", ["IT_ADMIN"])
    return user


def add_many_users(db, total):
    """利用中の社員の利用者を total 件まとめて入れる。"""
    common = "'BATCH', 'TEST', 'BATCH', 'TEST'"
    db.execute(
        "INSERT INTO employee (employee_no, employee_name, office_code, employment_status, created_by,"
        " created_program, updated_by, updated_program)"
        f" SELECT 'M' || lpad(n::text, 9, '0'), '架空 太郎', 'S01', '在籍', {common}"
        " FROM generate_series(1, %s) n", [total])
    db.execute(
        "INSERT INTO app_user (user_id, user_type, employee_no, login_id, mfa_required, user_status,"
        " created_by, created_program, updated_by, updated_program)"
        f" SELECT 'M' || lpad(n::text, 9, '0'), '社員', 'M' || lpad(n::text, 9, '0'),"
        f" 'many' || n || '@example.invalid', false, '利用中', {common}"
        " FROM generate_series(1, %s) n", [total])


def test_UT_1337_1000件を超える一覧は422(env, db):
    api = env.login(admin(env))
    add_many_users(db, 1000)  # 情報システム部の 1 件と合わせて 1,001 件
    response = api.get(USERS, params=ACTIVE)
    assert_error(response, 422, "RESULT_LIMIT_OVER",
                 "条件に合う利用者が 1,000 件を超えました。条件を絞ってください")
    assert "items" not in response.json()


def test_UT_1487_検索は参照の操作記録を残す(env, db):
    it = admin(env)
    env.add_user("jimu01", ["SALES_ADMIN"])
    env.add_user("jimu02", ["SALES_ADMIN"], status="停止")
    api = env.login(it)
    body = assert_ok(api.get(USERS, params=ACTIVE))
    assert sorted(i["login_id"] for i in body["items"]) == ["it01", "jimu01"]
    assert [(r["user_id"], r["result"]) for r in db.logs("参照")] == [(it.user_id, "成功")]


def test_UT_1488_照会は社員の項目を返し参照を記録する(env, db):
    it = admin(env)
    target = env.add_user("user01@example.invalid", ["SALES_ADMIN"], user_id="U0001", name="架空 一郎",
                          last_login_at=ts("2027-09-30T18:00:00+09:00"))
    api = env.login(it)
    body = assert_ok(api.get(user_path("U0001")))
    assert body["login_id"] == "user01@example.invalid"
    assert body["employee_no"] == target.employee_no
    assert body["employee"]["employee_name"] == "架空 一郎"
    assert body["employee"]["email"] == target.email
    assert ts(body["last_login_at"].replace("Z", "+00:00")) == ts("2027-09-30T18:00:00+09:00")
    assert [(r["user_id"], r["result"]) for r in db.logs("参照")] == [(it.user_id, "成功")]


def test_UT_1489_照会の記録を書けないと中身を返さない(env, db):
    it = admin(env)
    env.add_user("user01@example.invalid", ["SALES_ADMIN"], user_id="U0001")
    api = env.login(it)
    db.break_operation_log()
    response = api.get(user_path("U0001"))
    assert_error(response, 500, "OPERATION_LOG_FAILED")
    assert "user01@example.invalid" not in response.text


def test_UT_1503_検索の記録を書けないと一覧を返さない(env, db):
    api = env.login(admin(env))
    db.break_operation_log()
    response = api.get(USERS, params=ACTIVE)
    assert_error(response, 500, "OPERATION_LOG_FAILED")
    assert "items" not in response.json()
    assert "it01" not in response.text
