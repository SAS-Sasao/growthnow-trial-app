"""FN-043 操作記録の照会（API-094。specs/unit/sales/FN-043.yaml）。"""
from __future__ import annotations

import csv
import io

from support import assert_error, assert_ok
from audit_support import LIMIT_OVER, LOG_FAILED, OCTOBER, URL, add_logs, auditor


def _rows(response) -> list[dict]:
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/csv"), response.headers["content-type"]
    return list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"), newline="")))


def test_UT_785_1001件は上限を超えて一覧を出さない(env, db):
    api = auditor(env)
    add_logs(db, 1001)
    response = api.get(URL, params=OCTOBER)
    assert_error(response, 422, "RESULT_LIMIT_OVER", LIMIT_OVER)
    assert "items" not in response.json()


def test_UT_786_1000件は返して参照の記録を1行残す(env, db):
    api = auditor(env)
    add_logs(db, 1000)
    before = len(db.logs("参照"))
    body = assert_ok(api.get(URL, params=OCTOBER))
    assert body["total"] == 1000
    assert len(db.logs("参照")) == before + 1


def test_UT_788_経理は照会できない(env, db):
    api = auditor(env, "keiri01", "ACCOUNTING")
    response = api.get(URL, params=OCTOBER)
    assert_error(response, 403, "FORBIDDEN", "この操作をする権限がありません")
    assert "items" not in response.json()


def test_UT_789_範囲が逆なら入力の誤り(env, db):
    api = auditor(env)
    response = api.get(URL, params={"operated_at_from": "2027-10-31T00:00:00+09:00",
                                    "operated_at_to": "2027-10-01T00:00:00+09:00"})
    assert_error(response, 400, "VALIDATION_ERROR")
    assert "items" not in response.json()


def test_UT_964_照会の記録を書けないと結果を返さない(env, db):
    api = auditor(env, user_id="U0005")
    add_logs(db, 120)
    logs = db.count("operation_log")
    db.break_operation_log()
    response = api.get(URL, params=OCTOBER)
    assert_error(response, 500, "OPERATION_LOG_FAILED", LOG_FAILED)
    assert "items" not in response.json()
    assert db.count("operation_log") == logs


def test_UT_1329_CSVは10万行まで(env, db):
    api = auditor(env)
    add_logs(db, 100_000)
    params = {**OCTOBER, "format": "csv"}
    assert len(_rows(api.get(URL, params=params))) == 100_000
    add_logs(db, 1)
    response = api.get(URL, params=params)
    assert_error(response, 422, "RESULT_LIMIT_OVER", LIMIT_OVER)
    assert not response.headers["content-type"].startswith("text/csv")


def test_UT_1492_結果で拒否を探して2列を出す(env, db):
    api = auditor(env)
    add_logs(db, 5)
    add_logs(db, 1, result="拒否")
    db.insert("operation_log", user_id=None, login_id_input="nobody", operated_at="2027-10-02T10:00:00+09:00",
              operation_type="ログイン", function_id="FN-042", result="拒否")
    params = {**OCTOBER, "result": "拒否"}
    body = assert_ok(api.get(URL, params=params))
    assert body["total"] == 2
    assert [r["result"] for r in body["items"]] == ["拒否", "拒否"]
    assert sorted(r.get("login_id_input") or "" for r in body["items"]) == ["", "nobody"]
    rows = _rows(api.get(URL, params={**params, "format": "csv"}))
    assert [r["結果"] for r in rows] == ["拒否", "拒否"]
    assert sorted(r["入力ログイン ID"] for r in rows) == ["", "nobody"]


def test_UT_1527_CSVの式に見える入力ログインIDは引用符を付ける(env, db):
    api = auditor(env)
    values = ["=1+1", "+a", "-a", "@a", "\ta", "\na"]
    for i, value in enumerate(values):
        db.insert("operation_log", user_id=None, login_id_input=value,
                  operated_at=f"2027-10-02T10:00:0{i}+09:00", operation_type="ログイン",
                  function_id="FN-042", result="拒否")
    rows = _rows(api.get(URL, params={**OCTOBER, "format": "csv"}))
    assert sorted(r["入力ログイン ID"] for r in rows) == sorted("'" + v for v in values)
    assert not any(r["操作日時"].startswith("'") for r in rows)
