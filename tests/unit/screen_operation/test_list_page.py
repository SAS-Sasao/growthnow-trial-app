"""ListPage・SearchConditions（MD-31。PA-02・03）の単体テスト。仕様は specs/unit/sales/screen_operation.yaml。

ListPage.size(一覧の区画の高さ) → 1 ページの件数
ListPage.page_for(今の 1 行目, 新しい 1 ページの件数, 全部の件数) → ページの番号
SearchConditions.hidden_count(ほかの条件の値, はじめの値) → はじめの値と違う条件の数（範囲は {from, to} で 1 つ）
"""
from __future__ import annotations


def test_UT_1591_入る件数は高さから切り捨てで決まる(call):
    assert call("ListPage.size", [429], [430], [457], [458]) == [12, 13, 13, 14]


def test_UT_1592_件数の下限は5で上限は100(call):
    assert call("ListPage.size", [205], [206], [2865], [2866], [2900]) == [5, 5, 99, 100, 100]


def test_UT_1593_件数が変わったら今の1行目が入るページを出す(call):
    assert call("ListPage.page_for", [27, 10, 40]) == [3]


def test_UT_1594_最後のページと0件(call):
    assert call("ListPage.page_for", [40, 13, 40], [40, 13, 0]) == [4, 1]


USERS = {"所属の医療機関": "", "所属営業所": "", "最終ログイン日時": {"from": "", "to": ""}}


def test_UT_1595_範囲は1つと数える(call):
    values = {"所属の医療機関": "", "所属営業所": "東京営業所", "最終ログイン日時": {"from": "2027-10-01", "to": "2027-10-31"}}
    assert call("SearchConditions.hidden_count", [values, USERS]) == [2]


def test_UT_1596_はじめの値だけなら0(call):
    assert call("SearchConditions.hidden_count", [USERS, USERS]) == [0]


def test_UT_1614_はじめの値のままの条件は数えない(call):
    first = {"状態": ["締め確定", "発行確定"], "医療機関": "", "郵送の要る請求先だけ": False}
    assert call("SearchConditions.hidden_count", [first, first], [{**first, "状態": ["発行確定"]}, first]) == [0, 1]
