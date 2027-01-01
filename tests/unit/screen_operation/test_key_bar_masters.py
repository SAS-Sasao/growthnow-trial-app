"""KeyBar・ListPage（MD-31。PA-01・02）の単体テストのうち、役割とタブで使えるキーが替わる画面の分。
仕様は specs/unit/sales/screen_operation.yaml の UT-1642〜1645。形は test_key_bar.py と同じ。

画面の状態の selected: 開いている 1 件（新しく入れているときは null）。row: タブの中の表で選んだ行（無ければ null）
KeyBar.items(画面の状態) → {keys, buttons, note}。note は、見るだけの区画を開いているときに帯の右の端へ出す文（ほかは null）
ListPage.openable({tab, roles}) → {open: 行を開けるか, tip: 一覧の使い方の文（開けないときは null）}
"""
from __future__ import annotations

OPS = {"back": "一覧へ戻る", "help": "ヘルプ", "new": "新しく入れる", "search": "探す", "clear": "条件を消す"}
CTRL_ENTER = {"key": "Enter", "ctrl": True}


def state(screen, **more):
    return {"side": "internal", "width": 1366, "screen": screen, "ops": OPS, "selected": None, **more}


def bar(call, *screens):
    """画面の状態ごとの {キー: 帯の並びの 1 つ} と note"""
    got = call("KeyBar.items", *[[s] for s in screens])
    return [({k["key"]: k for k in g["keys"]}, g.get("note")) for g in got]


def institution(role, tab, row=None):
    return state("SC-06", roles=[role], tab=tab, selected="取引中", row=row)


def test_UT_1642_役割とタブで使えるF2とF9が替わる(call):
    screens = (
        institution("SALES", "基本"),
        institution("SALES_ADMIN", "基本"),
        institution("ACCOUNTING", "与信限度"),
        institution("SALES_ADMIN", "納品先"),
        institution("QA_REGULATORY", "販売許可", row="高度管理医療機器等販売業"),
        state("SC-07", roles=["PRODUCT"], tab="標準単価の履歴", selected="販売中"),
        state("SC-08", roles=["SALES"]),
    )
    got = bar(call, *screens)
    assert [keys["F2"]["enabled"] for keys, _ in got] == [False, False, False, True, True, False, False]
    assert [keys["F9"]["enabled"] for keys, _ in got] == [False, True, True, True, True, True, False]
    labels = [keys["F9"]["label"] for keys, _ in got]
    for no, word in ((1, "変更"), (2, "設定"), (3, "足す"), (4, "変更"), (5, "足す")):
        assert labels[no].endswith(word), (no + 1, labels[no])


def test_UT_1642_見るだけの区画では帯に理由を出す(call):
    got = bar(call, institution("SALES", "基本"), institution("SALES_ADMIN", "基本"), institution("SALES_ADMIN", "納品先"))
    assert [note for _, note in got] == ["この区画は見るだけです", None, None]


def test_UT_1643_使えないキーは操作を返さずブラウザの動きだけを止める(call):
    def without(screen, *names, **more):
        return state(screen, ops={k: v for k, v in OPS.items() if k not in names}, **more)

    opened, closed = without("SC-23", "new", open=["view"]), without("SC-23", "new")
    pressed = (("F3", opened), ("F4", opened), ("F3", closed), ("F4", closed),
               ("Escape", without("SC-32", "back")), ("Escape", state("SC-32")),      # 仮のパスワードの間は、画面が戻るを渡さない
               ("F1", without("SC-34", "help")), ("F4", without("SC-35", "clear")))
    got = call("KeyBar.resolve", *[[{"key": key}, screen] for key, screen in pressed])
    assert [r["op"] for r in got] == [None, None, "search", "clear", None, "back", None, None]
    assert all(r["prevent"] for r in got)
    [(keys, _), (usual, _)] = bar(call, opened, closed)
    assert [keys[k]["enabled"] for k in ("F3", "F4")] == [False, False]      # 帯も使えない見た目にする
    assert [usual[k]["enabled"] for k in ("F3", "F4")] == [True, True]


TABS = (("医療機関", "SALES_ADMIN"), ("医療機関", "SALES"), ("請求先", "ACCOUNTING"), ("請求先", "SALES_ADMIN"),
        ("商品", "PRODUCT"), ("商品", "LOGISTICS"), ("契約単価", "SALES_ADMIN"), ("契約単価", "BRANCH_MANAGER"))


def test_UT_1644_マスタ一覧のF2は新しく登録できる役割だけが使える(call):
    got = bar(call, *[state("SC-21", tab=tab, roles=[role]) for tab, role in TABS])
    assert [keys["F2"]["enabled"] for keys, _ in got] == [True, False] * 4


def test_UT_1645_行を開けるのは開く先の画面を使える役割だけ(call):
    rows = (("商品", "PRODUCT"), ("商品", "SALES_ADMIN"), ("請求先", "ACCOUNTING"), ("請求先", "SALES_ADMIN"),
            ("医療機関", "SALES"), ("契約単価", "BRANCH_MANAGER"))
    got = call("ListPage.openable", *[[{"tab": tab, "roles": [role]}] for tab, role in rows])
    can, cannot = {"open": True, "tip": "行を選んで Enter で開く"}, {"open": False, "tip": None}
    assert got == [can, cannot, can, cannot, can, can]
