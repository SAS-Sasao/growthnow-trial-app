"""KeyBar（MD-31。PA-01・27）の単体テストのうち、タブを切り替える F7・F8 の分。仕様は specs/unit/sales/screen_operation.yaml の UT-1722〜1726。

画面の状態の tabs: 出しているタブの名前を並びの順に。closed: そのうち押せないタブ。tab: 開いているタブ。タブの無い画面は tabs を渡さない
KeyBar.resolve → {op, label, prevent, to}。op は prevTab・nextTab、to は移る先のタブの名前
KeyBar.items → keys の F7・F8 は、tabs を渡した画面だけに入る
"""
from __future__ import annotations

MASTERS = ["医療機関", "請求先", "商品", "契約単価"]
HOSPITAL = ["基本", "Web 注文と EDI", "請求の設定", "与信限度", "販売許可", "90 日未満の了承", "納品先"]
PRODUCT = ["商品", "標準単価の履歴"]
OPS = {"back": "一覧へ戻る", "help": "ヘルプ", "new": "新しく登録", "search": "探す", "clear": "条件を消す"}
STOP, LEAVE = (None, True), (None, False)


def state(screen, tabs, tab, role, **more):
    return {"side": "internal", "width": 1366, "screen": screen, "ops": OPS, "selected": None, "tabs": tabs, "tab": tab, "roles": [role], **more}


def masters(tab, **more):
    return state("SC-21", MASTERS, tab, "SALES_ADMIN", **more)


def no_tabs():
    return {"side": "internal", "width": 1366, "screen": "SC-22", "ops": OPS, "selected": None}


NEW_HOSPITAL = state("SC-06", HOSPITAL, "請求の設定", "SALES_ADMIN", closed=HOSPITAL[3:])
NEW_PRODUCT = state("SC-07", PRODUCT, "商品", "PRODUCT", closed=PRODUCT[1:])


def press(call, *pairs):
    return call("KeyBar.resolve", *[[key if isinstance(key, dict) else {"key": key}, screen] for key, screen in pairs])


def moved(result):
    return result["op"], result["label"], result.get("to"), result["prevent"]


def still(results):
    return [(r["op"], r["prevent"]) for r in results]


def test_UT_1722_F7とF8で前と次のタブを返す(call):
    billing = state("SC-06", HOSPITAL, "請求の設定", "ACCOUNTING", selected="取引中")
    viewing = state("SC-06", HOSPITAL, "基本", "SALES", selected="取引中")
    got = press(call, ("F7", masters("請求先")), ("F8", masters("請求先")), ("F7", billing), ("F8", billing), ("F8", viewing))
    assert [moved(r) for r in got] == [
        ("prevTab", "前のタブ", "医療機関", True), ("nextTab", "次のタブ", "商品", True),
        ("prevTab", "前のタブ", "Web 注文と EDI", True), ("nextTab", "次のタブ", "与信限度", True),
        ("nextTab", "次のタブ", "Web 注文と EDI", True)]


def test_UT_1723_移る先が無ければ止めるだけで_押せないタブは飛ばす(call):
    between = ["1 つ目", "2 つ目", "3 つ目"]
    got = press(call, ("F7", masters("医療機関")), ("F8", masters("契約単価")), ("F8", NEW_HOSPITAL), ("F8", NEW_PRODUCT),
                ("F8", state("SC-06", between, "1 つ目", "SALES_ADMIN", closed=["2 つ目"])),
                ("F7", state("SC-06", between, "3 つ目", "SALES_ADMIN", closed=["2 つ目"])))
    assert still(got[:4]) == [STOP] * 4
    assert [(r["op"], r.get("to")) for r in got[4:]] == [("nextTab", "3 つ目"), ("prevTab", "1 つ目")]


def test_UT_1724_タブの無い画面と携帯の幅と医療機関向けではブラウザに任せる(call):
    screens = (no_tabs(), masters("請求先", width=390), masters("請求先", side="portal"))
    assert still(press(call, *[(key, screen) for screen in screens for key in ("F7", "F8")])) == [LEAVE] * 6


def test_UT_1725_変換と窓と処理の途中と押したままでは移らない(call):
    stopped = (masters("請求先", open=["window"]), masters("請求先", open=["picker"]), masters("請求先", busy=True))
    got = press(call, ({"key": "F8", "composing": True}, masters("請求先")), *[("F8", screen) for screen in stopped])
    assert still(got) == [LEAVE, STOP, STOP, STOP]
    held = press(call, *[({"key": "F8", "repeat": repeat}, masters("請求先")) for repeat in (False, True, True)])
    assert still(held) == [("nextTab", True), STOP, STOP]


def test_UT_1726_帯のF7とF8はタブのある画面だけに並ぶ(call):
    screens = (masters("医療機関"), masters("商品"), masters("契約単価"), NEW_HOSPITAL, no_tabs())
    *tabbed, plain = [g["keys"] for g in call("KeyBar.items", *[[screen] for screen in screens])]
    for keys in tabbed:
        assert [k["key"] for k in keys] == ["Esc", "F1", "F2", "F3", "F4", "F7", "F8", "F9"]
        assert {k["key"]: k["label"] for k in keys if k["key"] in ("F7", "F8")} == {"F7": "前のタブ", "F8": "次のタブ"}
    off = [[k["key"] for k in keys if k["key"] in ("F7", "F8") and not k["enabled"]] for keys in tabbed]
    assert off == [["F7"], [], ["F8"], ["F8"]]
    assert [k["key"] for k in plain] == ["Esc", "F1", "F2", "F3", "F4", "F9"]
