"""FN-043 操作記録の照会が利用者の氏名とログイン ID を返す（API-094。UT-1641。DC-208）。"""
from __future__ import annotations

import csv
import io

from audit_support import OCTOBER, URL, auditor
from support import assert_ok


def _add(db, at, user_id, login_id_input=None, result="成功"):
    db.insert("operation_log", user_id=user_id, login_id_input=login_id_input, operated_at=at,
              operation_type="ログイン", function_id="FN-042", result=result)


def test_UT_1641_利用者の氏名とログインIDを返しCSVにも出す(env, db):
    api = auditor(env)
    employee = env.add_user("emp01", ["SALES_ADMIN"], name="架空 一郎")
    contact = env.add_user("byoin01", ["HOSPITAL_ORDER"], name="架空 花子")
    _add(db, "2027-10-03T10:00:00+09:00", employee.user_id)
    _add(db, "2027-10-02T10:00:00+09:00", contact.user_id)
    _add(db, "2027-10-01T10:00:00+09:00", None, "nobody", result="拒否")
    expected = [("架空 一郎", "emp01", ""), ("架空 花子", "byoin01", ""), ("", "", "nobody")]

    body = assert_ok(api.get(URL, params=OCTOBER))
    assert [(r.get("display_name") or "", r.get("login_id") or "", r.get("login_id_input") or "")
            for r in body["items"]] == expected
    assert [r.get("user_id") for r in body["items"]] == [employee.user_id, contact.user_id, None]

    response = api.get(URL, params={**OCTOBER, "format": "csv"})
    assert response.status_code == 200, response.text
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"), newline="")))
    # 直前の照会の記録（11 月）は 10 月の範囲に入らない
    assert [(r.get("氏名"), r.get("ログイン ID"), r.get("入力ログイン ID")) for r in rows] == expected
