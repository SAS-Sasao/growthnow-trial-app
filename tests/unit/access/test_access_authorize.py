"""FN-042 権限の確認・セッションの期限・Origin・入口（specs/unit/sales/FN-042.yaml）。

UT-1475・1476・1477・1510（見られる範囲）は test_access_data_scope.py にある。
"""
from __future__ import annotations

import pytest

from support import (ROOT, URL_INTERNAL, URL_PORTAL, assert_error, assert_ok, ts, user_path)

EXPIRED = "ログインの期限が切れました。ログインし直してください"
FORBIDDEN = "この操作をする権限がありません"


def test_UT_764_停止の前のセッションは401(env, db):
    admin = env.add_user("it01", ["IT_ADMIN"])
    user = env.add_user("user01@example.invalid", ["SALES_ADMIN"], user_id="U0001")
    old = env.login(user)
    api = env.login(admin)
    assert_ok(api.post(user_path("U0001", "suspend"), json={"version": 1, "suspended_on": "2027-10-01"}))
    assert_error(old.get("/api/internal/me"), 401, "UNAUTHENTICATED", EXPIRED)
    assert db.user("U0001")["user_status"] == "停止"


def test_UT_779_30分の1秒前の操作は有効(env, db):
    user = env.add_user("jimu01", ["SALES_ADMIN"])
    env.clock.set("2027-10-01T10:00:00+09:00")
    api = env.login(user)
    env.clock.set("2027-10-01T10:29:59+09:00")
    assert_ok(api.get("/api/internal/me"))
    assert [s["last_accessed_at"] for s in db.sessions(user.user_id)] == [ts("2027-10-01T10:29:59+09:00")]


def test_UT_780_30分ちょうどの操作は401でセッションを消す(env, db):
    user = env.add_user("jimu01", ["SALES_ADMIN"])
    env.clock.set("2027-10-01T10:00:00+09:00")
    api = env.login(user)
    env.clock.set("2027-10-01T10:30:00+09:00")
    assert_error(api.get("/api/internal/me"), 401, "UNAUTHENTICATED", EXPIRED)
    assert db.sessions(user.user_id) == []


def test_UT_781_経理は役割を割り当てられない(env, db):
    accounting = env.add_user("keiri01", ["ACCOUNTING"])
    env.add_user("user01@example.invalid", ["SALES_ADMIN"], user_id="U0001")
    api = env.login(accounting)
    response = api.put(user_path("U0001", "roles"), json={"version": 1, "role_codes": ["ACCOUNTING"]})
    assert_error(response, 403, "FORBIDDEN", FORBIDDEN)
    assert db.roles_of("U0001") == ["SALES_ADMIN"]


def test_UT_1342_仮のパスワードの間は使える口が限られる(env, db):
    user = env.add_user("jimu01", ["SALES_ADMIN", "ACCOUNTING"], in_users_file=False)
    password = "Kakuu-Temp-2027x"
    env.app
    env.spy.create_account("jimu01", user.email, password)
    api = env.client()
    assert_ok(env.local_login(api, "jimu01", password))
    assert_ok(api.get("/api/internal/me"))
    assert_ok(api.get("/api/help"))
    assert_error(api.get("/api/internal/invoices"), 403, "PASSWORD_CHANGE_REQUIRED")
    changed = api.post("/api/auth/password",
                       json={"current_password": password, "new_password": "Kakuu-pass-2027"})
    assert changed.status_code == 204, changed.text
    logout = api.post("/api/internal/auth/logout", json={"reason": "操作"})
    assert logout.status_code == 204, logout.text


def test_UT_1343_想定外の例外は500で中身を返さない(env):
    # API-063 の処理は後の feature なので、組み立てた app に例外を上げる道を足して同じ入口の扱いを確かめる
    app = env.app

    def boom():
        raise RuntimeError("test-secret-detail")

    app.add_api_route("/__test_boom", boom, methods=["GET"])
    response = env.client().get("/__test_boom")
    assert_error(response, 500, "INTERNAL_ERROR",
                 "システムの中で誤りが起きました。時間をおいてもう一度操作してください")
    assert "test-secret-detail" not in response.text
    assert "RuntimeError" not in response.text
    assert "Traceback" not in response.text


def _screens_for(role):
    import yaml

    spec = yaml.safe_load((ROOT / "docs/02-design/02-screens/screens.yaml").read_text(encoding="utf-8"))
    return {s["id"] for s in spec["items"] if role in s.get("roles", [])}


def test_UT_1344_ヘルプは窓口と役割の画面の使い方だけ(env):
    user = env.add_user("jimu01", ["SALES_ADMIN"])
    api = env.login(user)
    body = assert_ok(api.get("/api/help"))
    assert body["contact"]["phone_no"] == "00-0000-0000"
    assert "平日 7〜22 時" in body["contact"]["hours"]
    assert "土曜 8〜17 時" in body["contact"]["hours"]
    shown = {s["screen_id"] for s in body["screens"]}
    assert shown, body
    assert "SC-22" not in shown
    assert shown <= _screens_for("SH-02"), shown - _screens_for("SH-02")
    assert all(s["usage"] for s in body["screens"])


def test_UT_1474_役割の付け替えの前後(env, db):
    admin = env.add_user("it01", ["IT_ADMIN"])
    user = env.add_user("user01@example.invalid", ["SALES_ADMIN"], user_id="U0001")
    old = env.login(user)
    before = old.get("/api/internal/order-requests")
    assert before.status_code not in (401, 403), before.text
    api = env.login(admin)
    assert_ok(api.put(user_path("U0001", "roles"), json={"version": 1, "role_codes": ["ACCOUNTING"]}))
    assert_error(old.get("/api/internal/order-requests"), 401, "UNAUTHENTICATED")
    again = env.login(user)
    assert_error(again.get("/api/internal/order-requests"), 403, "FORBIDDEN", FORBIDDEN)


def test_UT_1509_預託営業は受注を検索できない(env):
    user = env.add_user("yotaku01", ["CONSIGNMENT_SALES"])
    api = env.login(user)
    response = api.get("/api/internal/orders")
    assert_error(response, 403, "FORBIDDEN", FORBIDDEN)
    assert "items" not in response.json()


# ---------------------------------------------------------------- Origin（OriginGuard）
def _rejected_update(env, db, origin):
    admin = env.add_user("it01", ["IT_ADMIN"])
    env.add_user("user01@example.invalid", ["SALES_ADMIN"], user_id="U0001")
    api = env.login(admin)
    response = api.put(user_path("U0001"), origin=origin,
                       json={"version": 1, "login_id": "user01b@example.invalid"})
    assert_error(response, 403, "FORBIDDEN", FORBIDDEN)
    row = db.user("U0001")
    assert (row["login_id"], row["version"]) == ("user01@example.invalid", 1)


def test_UT_1485_よそのOriginの更新は403(env, db):
    assert URL_INTERNAL != URL_PORTAL
    _rejected_update(env, db, "https://evil.example.test")


def test_UT_1523_医療機関向けのOriginで社内の更新は403(env, db):
    _rejected_update(env, db, URL_PORTAL)


def test_UT_1524_Originの無い更新は403(env, db):
    _rejected_update(env, db, None)


@pytest.mark.parametrize("origin", [URL_INTERNAL, URL_PORTAL], ids=["社内", "医療機関"])
def test_UT_1525_両方が使う口は2つのOriginを通す(env, origin):
    user = env.add_user("jimu01", ["SALES_ADMIN"])
    response = env.client().post("/api/auth/local/login", origin=origin,
                                 json={"login_id": "jimu01", "password": user.code})
    assert_ok(response)
