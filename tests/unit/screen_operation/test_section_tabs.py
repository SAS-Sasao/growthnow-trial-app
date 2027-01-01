"""SectionTabs（MD-31。PA-22・27）の単体テスト。仕様は specs/unit/sales/screen_operation.yaml。

タブの名前は、画面の区画の名前から直せる役割の添え書きを除いた物（画面詳細 SC-06・SC-35）。
SectionTabs.first({screen, roles}) → 初めに開くタブの名前
SectionTabs.marks({input, errors}) → {mark: null か "入力中" か "✕", count, read}
SectionTabs.discard({dirty, operation, tab}) → {message: null か MSG の番号, targets}
  operation: back（画面を戻る）・row（ほかの行を選ぶ）・switch（タブを替える）・show（暦を出す）。tab は row の表のあるタブ
SectionTabs.saved({dirty, action, result}) → {refresh: [最新に替えるタブ], dirty: [入力の印が残るタブ]}
  action: 押した操作の名前。result: ok（保存できた）・reload（読み直した）・failed（失敗した）
SectionTabs.errors({errors: {タブ: 件数}, action}) → 印を付けるタブと件数
SectionTabs.move({tabs, disabled, current, key}) → 移った先のタブの名前（動かなければ同じ）
"""
from __future__ import annotations

HOSPITAL = ["基本", "Web 注文と EDI", "請求の設定", "与信限度", "販売許可", "90 日未満の了承", "納品先"]
CALENDAR = ["営業日カレンダー", "センター稼働日"]
BASIC, EDI, BILLING, CREDIT, LICENSE, CONSENT, DESTINATION = HOSPITAL
RIGHT, LEFT = "ArrowRight", "ArrowLeft"


def test_UT_1634_初めに開くのは直せる区画の最初のタブ(call):
    cases = (("SC-06", "SALES_ADMIN", BASIC), ("SC-06", "IT_ADMIN", EDI), ("SC-06", "ACCOUNTING", BILLING),
             ("SC-06", "QA_REGULATORY", LICENSE), ("SC-06", "SALES", BASIC), ("SC-35", "LOGISTICS", CALENDAR[1]))
    got = call("SectionTabs.first", *[[{"screen": s, "roles": [r]}] for s, r, _ in cases])
    assert got == [tab for *_, tab in cases]


def test_UT_1635_タブの印は入力中より誤りを出す(call):
    got = call("SectionTabs.marks", *[[{"input": i, "errors": n}] for i, n in ((False, 0), (True, 0), (True, 1), (False, 2))])
    assert got == [
        {"mark": None, "count": None, "read": None}, {"mark": "入力中", "count": None, "read": "入力中"},
        {"mark": "✕", "count": 1, "read": "誤り 1 件"}, {"mark": "✕", "count": 2, "read": "誤り 2 件"}]


def test_UT_1636_消える入力があるときだけ聞く(call):
    cases = (([BASIC, DESTINATION], "back", None), ([], "back", None), ([BASIC], "row", DESTINATION),
             ([DESTINATION], "row", DESTINATION), ([BASIC], "switch", None), (CALENDAR, "show", None))
    got = call("SectionTabs.discard", *[[{"dirty": d, "operation": o, "tab": t}] for d, o, t in cases])
    assert [(g["message"], g["targets"]) for g in got] == [
        ("MSG-C12", [BASIC, DESTINATION]), (None, []), (None, []), ("MSG-C25", [DESTINATION]), (None, []),
        ("MSG-C25", CALENDAR)]


def test_UT_1638_保存したタブだけを最新に替える(call):
    dirty = [BASIC, EDI, DESTINATION]
    got = call("SectionTabs.saved", *[[{"dirty": dirty, "action": a, "result": r}] for a, r in (
        ("医療機関を変更", "ok"), ("納品先を変更", "ok"), ("医療機関を変更", "reload"), ("納品先を変更", "failed"))])
    hospital = {"refresh": [BASIC, EDI], "dirty": [DESTINATION]}
    assert got == [hospital, {"refresh": [DESTINATION], "dirty": [BASIC, EDI]}, hospital, {"refresh": [], "dirty": dirty}]


def test_UT_1639_誤りの印は押した操作が保存するタブだけ(call):
    errors = {BASIC: 1, BILLING: 1, DESTINATION: 1}
    got = call("SectionTabs.errors", *[[{"errors": errors, "action": a}] for a in
                                       ("医療機関を登録", "医療機関を変更", "納品先を変更")])
    assert got == [{BASIC: 1, BILLING: 1}, {BASIC: 1}, {DESTINATION: 1}]


def test_UT_1646_左右のキーは押せるタブの中で移り端で止まる(call):
    new = [CREDIT, LICENSE, CONSENT, DESTINATION]       # 新しく登録する間は押せない
    cases = ((new, BASIC, RIGHT, EDI), (new, BASIC, LEFT, BASIC), (new, BILLING, RIGHT, BILLING),
             ([], BILLING, RIGHT, CREDIT), ([], DESTINATION, RIGHT, DESTINATION))
    got = call("SectionTabs.move", *[[{"tabs": HOSPITAL, "disabled": d, "current": c, "key": k}] for d, c, k, _ in cases])
    assert got == [to for *_, to in cases]
