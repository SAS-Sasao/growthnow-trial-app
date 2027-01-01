"""SectionTabs.saved（MD-31。PA-27）を、商品マスタ登録と営業日カレンダー登録で使うときの単体テスト。仕様は specs/unit/sales/screen_operation.yaml。"""
from __future__ import annotations


def test_UT_1714_商品と暦でも保存したタブだけを最新に替える(call):
    product, calendar = ["商品", "標準単価の履歴"], ["営業日カレンダー", "センター稼働日"]
    got = call("SectionTabs.saved", *[[{"dirty": d, "action": a, "result": r}] for d, a, r in (
        (product, "商品を変更", "reload"), (product, "標準単価を足す", "ok"), (calendar, "営業日カレンダーを保存", "reload"))])
    assert got == [{"refresh": product[:1], "dirty": product[1:]}, {"refresh": product[1:], "dirty": product[:1]},
                   {"refresh": calendar[:1], "dirty": calendar[1:]}]
