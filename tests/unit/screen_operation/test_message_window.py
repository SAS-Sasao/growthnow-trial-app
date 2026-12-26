"""MessageWindow・MessageQueue（MD-31。PA-23）の単体テスト。仕様は specs/unit/sales/screen_operation.yaml。

MessageWindow.view(種類) → {heading, role, buttons, focus}
MessageWindow.press(窓, 押したキー) → {answer, focus}。窓は {kind, focus}。answer は いいえ・はい・閉じる・null（開いたまま）
MessageWindow.error_items(誤りの欄の名前の並び) → {items, more}
MessageQueue.push(待っている知らせ, 足す知らせ) → 待っている知らせ
MessageQueue.next(待っている知らせ) → {message, rest}
"""
from __future__ import annotations

import pytest


def press(call, kind, focus, **event):
    [got] = call("MessageWindow.press", [{"kind": kind, "focus": focus}, event])
    return got


def note(kind, **more):
    return {"kind": kind, "id": f"{kind}の文", "target": None, **more}


def test_UT_1576_種類ごとの見出しとボタンと役割(call):
    got = call("MessageWindow.view", ["完了"], ["エラー"], ["注意"], ["確認"])
    assert [v["heading"] for v in got] == ["● 完了", "✕ エラー", "▲ 注意", "？ 確認"]
    assert [v["buttons"] for v in got] == [["閉じる"]] * 3 + [["いいえ", "はい"]]
    assert [v["focus"] for v in got] == ["閉じる"] * 3 + ["いいえ"]
    assert [v["role"] for v in got] == ["dialog"] + ["alertdialog"] * 3


@pytest.mark.parametrize("focus,key,answer", [
    ("いいえ", "Enter", "いいえ"), ("はい", "Enter", "はい"), ("いいえ", "Escape", "いいえ"), ("はい", "Escape", "いいえ")])
def test_UT_1577_確認の窓のEnterとEsc(call, focus, key, answer):
    assert press(call, "確認", focus, key=key)["answer"] == answer


def test_UT_1578_押したままのEnterでは決めない(call):
    assert press(call, "確認", "はい", key="Enter", repeat=True)["answer"] is None


def test_UT_1579_矢印とTabで窓の中だけを移る(call):
    moves = [press(call, "確認", focus, key=key) for focus, key in
             (("いいえ", "ArrowRight"), ("いいえ", "Tab"), ("はい", "ArrowLeft"), ("はい", "Tab"))]
    assert [m["focus"] for m in moves] == ["はい", "はい", "いいえ", "いいえ"]     # 最後は窓の外へ出ずに先頭へ回る
    assert [m["answer"] for m in moves] == [None] * 4


def test_UT_1580_直す所は5件まで並べ残りは数で出す(call):
    names = ["ログイン ID", "社員番号", "氏名", "所属営業所", "メールアドレス", "役割の選択"]
    five, six = call("MessageWindow.error_items", [names[:5]], [names])
    assert five == {"items": names[:5], "more": None}
    assert six == {"items": names[:5], "more": "ほか 1 件"}


def taken(call, waiting):
    """空になるまで 1 つずつ取り出した知らせの種類。"""
    out = []
    while waiting:
        [got] = call("MessageQueue.next", [waiting])
        out.append(got["message"]["id"])
        waiting = got["rest"]
    return out


def queued(call, *notes):
    waiting = []
    for n in notes:
        [waiting] = call("MessageQueue.push", [waiting, n])
    return waiting


def test_UT_1581_重なったらエラー_注意_確認_完了の順(call):
    waiting = queued(call, *[note(k) for k in ("完了", "確認", "注意", "エラー")])
    assert taken(call, waiting) == ["エラーの文", "注意の文", "確認の文", "完了の文"]


def test_UT_1582_ログインの期限切れはほかの知らせを捨てる(call):
    waiting = queued(call, note("完了"), note("エラー"), note("注意", id="MSG-C06"))
    assert taken(call, waiting) == ["MSG-C06"]


def test_UT_1583_同じ番号と対象の知らせは1件にまとめる(call):
    same = note("エラー", id="MSG-C16", target="ログイン ID")
    assert len(queued(call, same, same, same)) == 1


def test_UT_1584_対象が違えば別の知らせ(call):
    assert len(queued(call, *[note("エラー", id="MSG-C16", target=t) for t in ("ログイン ID", "社員番号")])) == 2


@pytest.mark.parametrize("kind", ["完了", "エラー", "注意"])
def test_UT_1623_前の窓から押したままのEnterでは閉じない(call, kind):
    held = press(call, kind, "閉じる", key="Enter", repeat=True)
    again = press(call, kind, "閉じる", key="Enter", repeat=False)
    assert (held["answer"], again["answer"]) == (None, "閉じる")
