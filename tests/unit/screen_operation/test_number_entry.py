"""NumberEntry と、DateEntry の印（MD-31。PA-15）の単体テスト。仕様は specs/unit/sales/screen_operation.yaml。

NumberEntry.plain(文字) → 数字だけの値。読めない形は、入れたまま返す
NumberEntry.partial(文字) → 3 桁ごとのカンマを打っている途中か
"""
from __future__ import annotations


def test_UT_1719_利用者の打てる文字は途中までの印にならない(call):
    texts = ["(途中まで)", "資料が(途中まで)です", {"price": "900", "rejectReason": "資料が(途中まで)です"}]
    assert call("DateEntry.incomplete", *[[text] for text in texts]) == [False, False, False]


def test_UT_1720_カンマと全角と空白を除いて数字だけにする(call):
    texts = ["50000000", "50,000,000", "５０，０００，０００", " 50000 ", "", "5,00", "12a", "-1", "1.5"]
    assert call("NumberEntry.plain", *[[text] for text in texts]) == [
        "50000000", "50000000", "50000000", "50000", "", "5,00", "12a", "-1", "1.5"]


def test_UT_1721_カンマを打っている途中が分かる(call):
    texts = ["1,", "1,0", "1,00", "1,000", "1,000,", ",1", "1,,0", "12a", "1234,5"]
    assert call("NumberEntry.partial", *[[text] for text in texts]) == [True, True, True, False, True, False, False, False, False]
