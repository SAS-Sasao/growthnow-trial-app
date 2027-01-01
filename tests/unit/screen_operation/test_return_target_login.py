"""ReturnTarget（MD-31。PA-23）の単体テストのうち、ログインの前の画面の分。仕様は specs/unit/sales/screen_operation.yaml。

窓を閉じた後にほかの画面へ移るときは、movedTo に移った先の画面の番号を渡し、返った値の to で移った先の戻る欄を見る。
"""
from __future__ import annotations


def test_UT_1647_再設定の完了を閉じたらログインIDの欄(call):
    got = call("ReturnTarget.of", [{"kind": "完了", "screen": "SC-31", "movedTo": "SC-11",
                                    "before": "パスワードを設定", "beforeGone": True}])
    assert got[0]["to"] == "ログイン ID"
