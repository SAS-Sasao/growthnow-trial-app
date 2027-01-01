"""KeyBar（MD-31。PA-01）の単体テスト。仕様は specs/unit/sales/screen_operation.yaml。

KeyBar.resolve(押したキー, 画面の状態) → {op, label, prevent}
  op: back・help・new・search・clear・primary・closeWindow・closePicker・closeView・showList。何もしないときは null
  label: 主な操作のときの名前。prevent: ブラウザの動きを止める印
  画面の状態の form: 欄のある区画のボタンの名前（ログインの前の画面）。欄で Enter を押したときは op が submit、label がその名前
KeyBar.items(画面の状態) → {keys: [{key, op, label, enabled}], buttons: [名前]}
"""
from __future__ import annotations

NONE, STOP, LEAVE = None, True, False
CTRL_ENTER = {"key": "Enter", "ctrl": True}
OPS = {"back": "メニューに戻る", "help": "ヘルプ", "new": "新しい利用者を入れる", "search": "探す", "clear": "条件を消す"}


def state(screen="SC-22", **more):
    """社内向け・幅 1366 で、何も開いていない画面。使える操作は画面が渡す。"""
    return {"side": "internal", "width": 1366, "screen": screen, "ops": OPS, "selected": None, **more}


def logs(**more):
    return state("SC-23", ops={k: v for k, v in OPS.items() if k != "new"}, **more)


def keys(*names):
    return [CTRL_ENTER if n == "Ctrl+Enter" else {"key": n} for n in names]


def ops(results):
    return [r["op"] for r in results]


def prevents(results):
    return [r["prevent"] for r in results]


def resolve(call, screen, *names, **event):
    return call("KeyBar.resolve", *[[{**k, **event}, screen] for k in keys(*names)])


def test_UT_1566_割り当てたキーで操作を返しブラウザの動きを止める(call):
    got = resolve(call, state(), "Escape", "F1", "F2", "F3", "F4", "F9")
    assert ops(got) == ["back", "help", "new", "search", "clear", "primary"]
    assert got[-1]["label"] == "利用者を登録"
    assert prevents(got) == [STOP] * 6


def test_UT_1567_CtrlEnterはF9と同じ主な操作(call):
    f9, enter = resolve(call, state(), "F9", "Ctrl+Enter")
    assert (enter["op"], enter["label"]) == (f9["op"], f9["label"]) == ("primary", "利用者を登録")


def test_UT_1568_割り当ての無いキーはブラウザに任せる(call):
    got = resolve(call, state(), "F5", "F11", "F12", "F6", "F7", "F8", "F10")
    assert ops(got) == [NONE] * 7
    assert prevents(got) == [LEAVE] * 7


def test_UT_1569_主な操作が探すの画面でF9は何もしないがブラウザの動きは止める(call):
    got = resolve(call, logs(), "F9")
    assert (ops(got), prevents(got)) == ([NONE], [STOP])


def test_UT_1570_日本語の変換の途中はどのキーも受けない(call):
    names = ("F1", "F2", "F3", "F4", "F6", "F9", "F10", "Enter", "Ctrl+Enter", "Escape")
    got = resolve(call, state(), *names, composing=True)
    assert ops(got) == [NONE] * len(names)
    assert prevents(got) == [LEAVE] * len(names)


def test_UT_1571_窓が開いている間は帯のキーを受けない(call):
    got = resolve(call, state(open=["window"]), "F1", "F2", "F3", "F4", "F9", "Ctrl+Enter")
    assert ops(got) == [NONE] * 6
    assert prevents(got) == [STOP] * 6


def test_UT_1572_処理の途中は登録も移動もしない(call):
    assert ops(resolve(call, state(busy=True), "F9", "Ctrl+Enter", "F2", "Escape")) == [NONE] * 4


def test_UT_1573_押したままのF9は1回目だけ受ける(call):
    first, *rest = call("KeyBar.resolve", *[[{"key": "F9", "repeat": r}, state()] for r in (False, True, True)])
    assert first["op"] == "primary"
    assert ops(rest) == [NONE, NONE]


def test_UT_1574_医療機関向けはキーの並びを返さずボタンだけを返す(call):
    screen = {"side": "portal", "width": 1366, "screen": "SC-02", "ops": {"back": "メニューに戻る"}, "selected": None}
    [got] = call("KeyBar.items", [screen])
    assert got == {"keys": [], "buttons": ["注文を出す"]}


def test_UT_1575_操作記録照会の帯は6つのキーを順に出しF2とF9は使えない(call):
    [got] = call("KeyBar.items", [logs()])
    assert [k["key"] for k in got["keys"]] == ["Esc", "F1", "F2", "F3", "F4", "F9"]
    assert [k["key"] for k in got["keys"] if not k["enabled"]] == ["F2", "F9"]


def test_UT_1601_主な操作が探すの画面のCtrlEnterは探す(call):
    assert ops(resolve(call, logs(), "Ctrl+Enter")) == ["search"]


def test_UT_1602_医療機関向けはEscとCtrlEnterだけを受ける(call):
    screen = {**state("SC-32"), "side": "portal"}
    got = resolve(call, screen, "Escape", "Ctrl+Enter", "F1", "F2", "F3", "F4", "F9")
    assert ops(got) == ["back", "primary"] + [NONE] * 5
    assert prevents(got)[2:] == [LEAVE] * 5


def test_UT_1603_メニューの画面で使うキーはF1だけ(call):
    got = resolve(call, state("SC-14", ops={"help": "ヘルプ"}), "F1", "Escape", "F2", "F3", "F4", "F9")
    assert ops(got) == ["help"] + [NONE] * 5


def test_UT_1604_小窓が開いている間はEscで小窓を閉じるだけ(call):
    assert ops(resolve(call, state(open=["picker"]), "F9", "F2", "Escape")) == [NONE, NONE, "closePicker"]


def test_UT_1605_Escは開いている物を手前から1つずつ閉じる(call):
    opened = (["window", "picker", "view"], ["picker", "view"], ["view"], ["entry"], [], ["alternate"])
    got = call("KeyBar.resolve", *[[{"key": "Escape"}, state("SC-12" if o == ["alternate"] else "SC-22", open=o)]
                                   for o in opened])
    assert ops(got) == ["closeWindow", "closePicker", "closeView", "back", "back", "showList"]


def test_UT_1606_開いているタブの操作を動かす(call):
    for tab, label in (("商品", "商品を登録"), ("標準単価の履歴", "標準単価を足す")):
        got = resolve(call, state("SC-07", tab=tab), "F9", "Ctrl+Enter")
        assert [(r["op"], r["label"]) for r in got] == [("primary", label)] * 2, tab


def test_UT_1619_社内向けも携帯の幅ではファンクションキーを受けない(call):
    got = resolve(call, state(width=390), "F1", "F2", "F3", "F4", "F9", "Escape", "Ctrl+Enter")
    assert ops(got) == [NONE] * 5 + ["back", "primary"]
    assert prevents(got)[:5] == [LEAVE] * 5


def test_UT_1620_取り返せない操作にはキーを当てない(call):
    screen = state(selected="利用中", danger=["利用者を止める"])
    [got] = call("KeyBar.items", [screen])
    assert "利用者を止める" not in [k["label"] for k in got["keys"]]
    assert {k["key"]: k["label"] for k in got["keys"]}["F9"] == "利用者を変更"


def test_UT_1621_新しく入れているか選んだかで主な操作が替わる(call):
    for selected, label in ((None, "利用者を登録"), ("利用中", "利用者を変更")):
        got = resolve(call, state(selected=selected), "F9", "Ctrl+Enter")
        assert [(r["op"], r["label"]) for r in got] == [("primary", label)] * 2, selected


def test_UT_1622_契約単価登録の主な操作は役割と行で変わる(call):
    clerk, manager = "SALES_ADMIN", "BRANCH_MANAGER"
    rows = (([clerk], None), ([clerk], "差し戻し"), ([manager], "入力"), ([clerk], "承認"), ([clerk, manager], "入力"))
    got = call("KeyBar.resolve", *[[{"key": "F9"}, state("SC-08", roles=roles, selected=row)] for roles, row in rows])
    assert [r["label"] for r in got[:3]] == ["契約単価を登録", "契約単価を変更", "承認して当てる"]
    assert (got[3]["op"], got[3]["prevent"]) == (NONE, STOP)
    assert got[4]["label"] == "契約単価を変更"      # 兼ねる人の承認はボタンだけ


def test_UT_1637_ログインの前の画面で受けるのは欄のEnterと戻るだけ(call):
    def before(screen, form, back=None):
        return {"side": "internal", "width": 1366, "screen": screen, "signedIn": False, "form": form,
                "ops": {"back": back} if back else {}, "selected": None}

    login = before("SC-11", "ログイン")
    resets = [before("SC-31", form, "ログインに戻る") for form in ("再設定を申し込む", "パスワードを設定")]
    for screen in (login, *resets):
        [enter] = resolve(call, screen, "Enter")
        assert (enter["op"], enter["label"]) == ("submit", screen["form"])
        got = resolve(call, screen, "F9", "Ctrl+Enter", "F1")
        assert (ops(got), prevents(got)) == ([NONE] * 3, [STOP] * 3), screen["form"]
    assert ops(resolve(call, login, "Escape")) == [NONE]
    for screen in resets:
        [esc] = resolve(call, screen, "Escape")
        assert (esc["op"], esc["label"]) == ("back", "ログインに戻る")
