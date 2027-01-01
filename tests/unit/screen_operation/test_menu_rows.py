"""MenuRows（MD-31。PA-24・25）の単体テスト。仕様は specs/unit/sales/screen_operation.yaml。

MenuRows.build({menu, screens, built}) → {rows: [{label, buttons: [{screen, label, ready}]}], first}
  menu は分類とボタンの並び（画面ごとの定義）、screens は使える画面、built は画面の側の登録の一覧。
  5 つ目からのボタンは、分類の名前の無い（label が空の）次の行に分ける。first は初めに選ぶボタンの {row, col}
MenuRows.move(行ごとのボタンの数, {row, col}, キー) → 移った先の {row, col}（動かなければ同じ）
MenuRows.press({screen, label, ready}, キー) → 移る先の画面の番号か null
MenuRows.favorites({roles, menu, screens, built}) → {items: [{screen, label}], shown}
MenuRows.move の 4 つ目の引数は画面の幅（px）。720 以下は 1 列で、上下でも左右でも前後のボタンへ移る
MenuRows.notices({notices: [{screen, count}], built}) → [{screen, count, ready}]（0 件は返さない）
"""
from __future__ import annotations

import pathlib

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[3]
AREAS = ("受注", "在庫と回収", "請求", "帳票とマスタ", "管理", "本人")


@pytest.fixture(scope="module")
def menu():
    """メニュー（社内）の分類とボタン。画面詳細 SC-14 の区画の項目と、押したときの移る先から作る。"""
    spec = yaml.safe_load((ROOT / "specs/design/sales/screens/SC-14.yaml").read_text(encoding="utf-8"))
    to = {e["trigger"].removesuffix("を押す"): e["next"] for e in spec["events"] if e["trigger"].endswith("を押す") and "next" in e}
    areas = {a["name"]: a["items"] for a in spec["layout"]["areas"]}
    return [{"label": name, "items": [{"screenId": to[i], "label": i} for i in areas[name]]} for name in AREAS]


def screens(menu):
    return [i["screenId"] for g in menu for i in g["items"]]


IT = ["SC-21", "SC-22", "SC-23", "SC-30", "SC-35", "SC-32", "SC-34"]      # 情報システム部の使える画面
RIGHT, LEFT, UP, DOWN = "ArrowRight", "ArrowLeft", "ArrowUp", "ArrowDown"


def labels(result):
    return [i["label"] for i in result["items"]]


def test_UT_1597_分類の順と準備中の印(call, menu):
    built = [s for s in screens(menu) if s != "SC-30"]
    [got] = call("MenuRows.build", [{"menu": menu, "screens": IT, "built": built}])
    assert [r["label"] for r in got["rows"]] == ["帳票とマスタ", "管理", "本人"]
    assert [(b["label"], b["ready"]) for b in got["rows"][1]["buttons"]] == [
        ("利用者・権限管理", True), ("操作記録照会", True), ("送信エラー一覧", False), ("営業日カレンダー登録", True)]


def test_UT_1616_5つ目からは次の行に折り返す(call):
    def group(n):
        return [{"label": "管理", "items": [{"screenId": f"SC-{i}", "label": f"機能 {i}"} for i in range(n)]}]

    every = [f"SC-{i}" for i in range(5)]
    four, five = call("MenuRows.build", *[[{"menu": group(n), "screens": every, "built": every}] for n in (4, 5)])
    assert [(r["label"], len(r["buttons"])) for r in four["rows"]] == [("管理", 4)]
    assert [(r["label"], len(r["buttons"])) for r in five["rows"]] == [("管理", 4), ("", 1)]


def test_UT_1624_初めに選ぶのは最初の行の最初のボタン(call, menu):
    [got] = call("MenuRows.build", [{"menu": menu, "screens": IT, "built": screens(menu)}])
    assert got["first"] == {"row": 0, "col": 0}
    assert got["rows"][0]["buttons"][0]["label"] == "マスタ一覧"


def test_UT_1625_全部が準備中でも分類の行を返す(call, menu):
    [got] = call("MenuRows.build", [{"menu": menu, "screens": ["SC-20", "SC-12"], "built": []}])
    assert [(r["label"], [(b["label"], b["ready"]) for b in r["buttons"]]) for r in got["rows"]] == [
        ("請求", [("請求書検索・一覧", False), ("入金消込", False)])]


def test_UT_1600_上下は同じ列かその行の最後へ(call):
    at = {"row": 1, "col": 3}
    assert call("MenuRows.move", [[1, 4, 2], at, DOWN], [[1, 4, 2], at, UP]) == [{"row": 2, "col": 1}, {"row": 0, "col": 0}]


def test_UT_1617_折り返しと端(call):
    rows = [1, 4, 1, 2]       # 帳票とマスタ 1・管理 5（4 と 1 に折り返す）・本人 2
    first, last = {"row": 0, "col": 0}, {"row": 3, "col": 1}
    fourth, fifth = {"row": 1, "col": 3}, {"row": 2, "col": 0}
    assert call("MenuRows.move", [rows, fourth, RIGHT], [rows, fifth, LEFT], [rows, fifth, RIGHT]) == [fifth, fourth, {"row": 3, "col": 0}]
    assert call("MenuRows.move", [rows, first, LEFT], [rows, first, UP], [rows, last, RIGHT], [rows, last, DOWN]) == [first, first, last, last]


def test_UT_1618_準備中は選べるが進まない(call):
    button = {"screen": "SC-30", "label": "送信エラー一覧"}
    assert call("MenuRows.press", [{**button, "ready": False}, "Enter"], [{**button, "ready": True}, "Enter"]) == [None, "SC-30"]
    assert call("MenuRows.move", [[4], {"row": 0, "col": 1}, RIGHT]) == [{"row": 0, "col": 2}]


CLERK, KEIRI, CHIEF, SYSTEM, AUDIT = "SALES_ADMIN", "ACCOUNTING", "BRANCH_MANAGER", "IT_ADMIN", "INTERNAL_AUDIT"


def favorites(call, menu, roles, waiting=()):
    every = screens(menu)
    return call("MenuRows.favorites", [{"roles": roles, "menu": menu, "screens": every,
                                        "built": [s for s in every if s not in waiting]}])[0]


def test_UT_1598_準備中の機能は出さない(call, menu):
    assert labels(favorites(call, menu, [CLERK], ["SC-10"])) == ["受注登録", "受注検索・一覧", "在庫照会"]


def test_UT_1599_6つに切る(call, menu):
    assert labels(favorites(call, menu, [CLERK, KEIRI, CHIEF])) == [
        "受注登録", "受注検索・一覧", "在庫照会", "帳票出力", "入金消込", "請求書検索・一覧"]


def test_UT_1615_準備中を除いてから6つに切る(call, menu):
    assert labels(favorites(call, menu, [CLERK, KEIRI, CHIEF], ["SC-10"])) == [
        "受注登録", "受注検索・一覧", "在庫照会", "入金消込", "請求書検索・一覧", "預託在庫消費一覧"]


def test_UT_1626_1つも無ければ区画を出さない(call, menu):
    assert favorites(call, menu, [SYSTEM, AUDIT], ["SC-22", "SC-23", "SC-30"]) == {"items": [], "shown": False}


def test_UT_1627_ちょうど6つなら全部(call, menu):
    got = favorites(call, menu, [CLERK, KEIRI])
    assert labels(got) == ["受注登録", "受注検索・一覧", "在庫照会", "帳票出力", "入金消込", "請求書検索・一覧"]
    assert got["shown"] is True


def test_UT_1631_携帯の幅は上下でも左右でも前後のボタンへ移る(call):
    rows = [2, 2]             # 注文 2 つ・本人 2 つ
    first, second = {"row": 0, "col": 0}, {"row": 0, "col": 1}
    third, last = {"row": 1, "col": 0}, {"row": 1, "col": 1}
    got = call("MenuRows.move", *[[rows, at, key, 720] for at, key in (
        (first, DOWN), (first, RIGHT), (third, UP), (third, LEFT), (first, UP), (first, LEFT), (last, DOWN), (last, RIGHT))])
    assert got == [second] * 4 + [first, first, last, last]


def test_UT_1632_パスワード変更とヘルプには準備中を付けない(call, menu):
    [got] = call("MenuRows.build", [{"menu": menu, "screens": ["SC-32", "SC-34", "SC-30"], "built": []}])
    assert [(b["screen"], b["ready"]) for r in got["rows"] for b in r["buttons"]] == [
        ("SC-30", False), ("SC-32", True), ("SC-34", True)]


def test_UT_1633_知らせは件数があるものだけで行き先が準備中なら押せない(call):
    def asked(count, built):
        return [{"notices": [{"screen": "SC-30", "count": count}], "built": built}]

    usable, waiting, zero = call("MenuRows.notices", asked(3, ["SC-30"]), asked(3, []), asked(0, ["SC-30"]))
    assert usable == [{"screen": "SC-30", "count": 3, "ready": True}]
    assert waiting == [{"screen": "SC-30", "count": 3, "ready": False}]
    assert zero == []
