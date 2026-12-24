"""FN-048 のバッチ用の利用者（UT-1494〜1497）。BATCH の行は初期データ登録で置く。"""
from __future__ import annotations

import pytest

from master_org_support import register, seven_files, user, wipe
from support import assert_error, user_path


@pytest.fixture
def initialised(env, db):
    """空の DB に初期データの 7 ファイルを入れる（BATCH の行・営業所 S01・役割 15 個ができる）。"""
    wipe(db)
    assert register(env, seven_files()).status == "正常終了"
    return env


def test_UT_1494_BATCHは1件だけで2回目は直さない(env, db):
    wipe(db)
    register(env, seven_files())
    first = db.user("BATCH")
    assert (first["user_type"], first["login_id"]) == ("バッチ", "BATCH")
    assert db.count("app_user") == 1
    register(env, seven_files())
    assert db.count("app_user") == 1
    assert db.user("BATCH") == first


def test_UT_1495_BATCHはログインできない(initialised, db):
    env = initialised
    env.add_to_users_file("BATCH")
    caller = env.client("社員")
    assert_error(env.local_login(caller, "BATCH", "123456"), 401, "LOGIN_FAILED")
    assert db.count("session") == 0


def test_UT_1496_BATCHは照会できない(initialised):
    env = initialised
    it = user(env, "it01", "IT_ADMIN")
    response = env.login(it).get(user_path("BATCH"))
    assert_error(response, 404, "NOT_FOUND", "見つかりません")


def test_UT_1497_BATCHは停止も役割の割り当てもできない(initialised, db):
    env = initialised
    it = user(env, "it01", "IT_ADMIN")
    api = env.login(it)
    before = db.user("BATCH")
    stop = api.post(user_path("BATCH", "suspend"), json={"version": before["version"],
                                                         "suspended_on": "2027-10-01"})
    assert_error(stop, 404, "NOT_FOUND")
    roles = api.put(user_path("BATCH", "roles"), json={"version": before["version"], "role_codes": ["IT_ADMIN"]})
    assert_error(roles, 404, "NOT_FOUND")
    assert db.user("BATCH")["user_status"] == before["user_status"]
    assert db.roles_of("BATCH") == []
