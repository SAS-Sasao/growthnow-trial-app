"""FN-052 MaintainInvoiceIssuer（UT-1405〜1413）。"""
from __future__ import annotations

import pytest

from master_org_support import ISSUER, add_issuer, history, issuer_body, issuer_row, operation_logs, user
from support import assert_error, assert_ok

CONFLICT = "他の人が先に更新しました。読み直してから、もう一度操作してください"
INVALID = "入力に誤りがあります。印の付いた欄を直してください"
LOG_FAILED = "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください"
FORBIDDEN = "この操作をする権限がありません"


@pytest.fixture
def people(env):
    env.clock.set("2027-10-01T09:00:00+09:00")
    return {"keiri": user(env, "keiri01", "ACCOUNTING"), "keiri2": user(env, "keiri02", "ACCOUNTING"),
            "jimu": user(env, "jimu01", "SALES_ADMIN")}


def test_UT_1405_未登録なら登録済が偽で項目は空(env, people):
    body = assert_ok(env.login(people["keiri"]).get(ISSUER))
    assert body["registered"] is False
    assert all(body.get(name) is None for name in [*issuer_body(), "version"])


def test_UT_1406_全部の項目を入れると1行できる(env, db, people):
    api = env.login(people["keiri"])
    assert assert_ok(api.put(ISSUER, json=issuer_body()))["version"] == 1
    row = issuer_row(db)
    assert row["setting_no"] == 1
    assert {name: row[name] for name in issuer_body()} == issuer_body()
    assert [(r["user_id"], r["result"]) for r in operation_logs(db)] == [("keiri01", "成功")]
    assert [h["operation"] for h in history(db, "invoice_issuer")] == ["登録"]
    shown = assert_ok(api.get(ISSUER))
    assert shown["registered"] is True
    assert {name: shown[name] for name in issuer_body()} == issuer_body()


def assert_saved_or_rejected(api, db, valid, **changes):
    response = api.put(ISSUER, json=issuer_body(**changes))
    if valid:
        assert_ok(response)
        row = issuer_row(db)
        assert {name: row[name] for name in changes} == changes
    else:
        assert_error(response, 400, "VALIDATION_ERROR", INVALID)
        assert db.count("invoice_issuer") == 0


@pytest.mark.parametrize("number,valid", [("T123456789012", False), ("T1234567890123", True),
                                          ("12345678901234", False)])
def test_UT_1407_登録番号はTと13桁の数字(env, db, people, number, valid):
    assert_saved_or_rejected(env.login(people["keiri"]), db, valid, registration_no=number)


@pytest.mark.parametrize("number,valid", [("12345678", True), ("123456789", False), ("１２３４５６７", False)])
def test_UT_1408_口座番号は半角の数字8桁まで(env, db, people, number, valid):
    assert_saved_or_rejected(env.login(people["keiri"]), db, valid, account_no=number)


@pytest.mark.parametrize("months,valid", [(-1, False), (0, True)])
def test_UT_1409_支払期限月数は0以上(env, db, people, months, valid):
    assert_saved_or_rejected(env.login(people["keiri"]), db, valid, payment_due_months=months)


def test_UT_1410_経理でない人は見ることも保存もできない(env, db, people):
    api = env.login(people["jimu"])
    assert_error(api.get(ISSUER), 403, "FORBIDDEN", FORBIDDEN)
    assert_error(api.put(ISSUER, json=issuer_body()), 403, "FORBIDDEN", FORBIDDEN)
    assert db.count("invoice_issuer") == 0


def test_UT_1411_古い版の保存は衝突して変えない(env, db, people):
    add_issuer(db, version=2)
    api = env.login(people["keiri"])
    response = api.put(ISSUER, json=issuer_body(address="架空県架空市 2 丁目", version=1))
    assert_error(response, 409, "VERSION_CONFLICT", CONFLICT)
    row = issuer_row(db)
    assert (row["address"], row["version"]) == ("架空県架空市 1 丁目", 2)


def test_UT_1412_行の無い画面から2人が保存すると後の人は衝突(env, db, people):
    first, second = env.login(people["keiri"]), env.login(people["keiri2"])
    assert assert_ok(first.get(ISSUER))["registered"] is False
    assert assert_ok(second.get(ISSUER))["registered"] is False
    assert_ok(first.put(ISSUER, json=issuer_body()))
    assert_error(second.put(ISSUER, json=issuer_body()), 409, "VERSION_CONFLICT", CONFLICT)
    assert db.count("invoice_issuer") == 1
    assert issuer_row(db)["version"] == 1


def test_UT_1413_操作記録を書けないと版2の値のまま(env, db, people):
    add_issuer(db, version=2)
    api = env.login(people["keiri"])
    db.break_operation_log()
    response = api.put(ISSUER, json=issuer_body(address="架空県架空市 2 丁目", version=2))
    assert_error(response, 500, "OPERATION_LOG_FAILED", LOG_FAILED)
    row = issuer_row(db)
    assert (row["address"], row["version"]) == ("架空県架空市 1 丁目", 2)
