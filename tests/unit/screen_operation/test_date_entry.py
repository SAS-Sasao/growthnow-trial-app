"""DateEntry（MD-31。PA-03・15）の単体テスト。仕様は specs/unit/sales/screen_operation.yaml。

DateEntry.read({value, half}) → 欄の値。half は、ブラウザが途中まで（入力として読めない）と知らせたか
DateEntry.incomplete(値か、値を持つ物) → 途中までの日付が残っているか
"""
from __future__ import annotations


def test_UT_1715_途中までの日付は空とも日付とも違う値になる(call):
    full, empty, half = call("DateEntry.read", [{"value": "2027-04-01", "half": False}], [{"value": "", "half": False}],
                             [{"value": "", "half": True}])
    assert (full, empty) == ("2027-04-01", "")
    assert half not in ("", None, "2027-04-01")


def test_UT_1716_途中までの日付が残っているかが分かる(call):
    [half] = call("DateEntry.read", [{"value": "", "half": True}])
    got = call("DateEntry.incomplete", ["2027-04-01"], [""], [half], [{"institution": "H0001", "range": {"from": half, "to": ""}}],
               [{"institution": "H0001", "range": {"from": "2027-04-01", "to": ""}}], [{"statuses": ["入力"], "user": None}])
    assert got == [False, False, True, True, False, False]
