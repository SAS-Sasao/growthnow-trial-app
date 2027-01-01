"""ErrorView・ReturnTarget（MD-31。PA-07・08・23）の単体テスト。仕様は specs/unit/sales/screen_operation.yaml。

ErrorView.of({code, on, target, own}) → {show, kind, message, target, field}
  on: action（操作のボタンを押した）・search（探した）・open（画面を開いた）・input（入力の途中）
  own: その画面のメッセージ {code: {id, kind}}。show: window・list・field・guide・login・password
ReturnTarget.of({kind, code, screen, before, beforeGone, errors, order, opened, movedTo, codeField, entryFirst, selectedRow, userType, own})
  → {to: 戻り先の名前, open: 先に開くタブか「ほかの条件」。無ければ null}
  errors: 誤りの欄の名前か {field, in: 欄の入っているタブか「ほかの条件」}。order: タブの並び。opened: いま開いている物。movedTo: 移った先の画面の番号
"""
from __future__ import annotations

import pytest

RELOAD = "「読み直す」のボタン"
BUTTON = "利用者を変更"


def view(call, *cases):
    return call("ErrorView.of", *[[{"on": "action", "target": "利用者", "own": {}, **c}] for c in cases])


def returned(call, *cases):
    return call("ReturnTarget.of", *[[{"kind": "エラー", "screen": "SC-22", **c}] for c in cases])


def back(call, *cases):
    return [r["to"] for r in returned(call, *cases)]


def test_UT_1585_窓の種類ごとの戻り先(call):
    first = {"before": "メールアドレス", "errors": ["氏名", "所属営業所"]}
    got = back(call, {**first, "kind": "完了", "errors": []}, {**first, "kind": "注意", "errors": []},
               {**first, "kind": "確認", "errors": []}, {**first, "code": "VALIDATION_ERROR"})
    assert got == ["メールアドレス"] * 3 + ["氏名"]


def test_UT_1586_元のボタンが無くなったら登録の欄か一覧の行へ(call):
    gone = {"kind": "完了", "before": "ロックを解除", "beforeGone": True}
    got = back(call, {**gone, "entryFirst": "ログイン ID", "selectedRow": "一覧の選んだ行"},
               {**gone, "entryFirst": None, "selectedRow": "一覧の選んだ行"})
    assert got == ["ログイン ID", "一覧の選んだ行"]


def test_UT_1587_操作のエラーはエラーの窓で共通の文(call):
    expected = {
        "VALIDATION_ERROR": "MSG-C09", "VERSION_CONFLICT": "MSG-C01", "LOCK_TIMEOUT": "MSG-C02",
        "IDEMPOTENCY_KEY_MISMATCH": "MSG-C04", "DUPLICATE_KEY": "MSG-C16", "MASTER_NOT_FOUND": "MSG-C22",
        "FORBIDDEN": "MSG-C05", "OPERATION_LOG_FAILED": "MSG-C07", "REPORT_OUTPUT_FAILED": "MSG-C15",
        "INTERNAL_ERROR": "MSG-C17"}
    targets = {"DUPLICATE_KEY": "ログイン ID", "MASTER_NOT_FOUND": "所属営業所", "REPORT_OUTPUT_FAILED": "請求一覧"}
    got = view(call, *[{"code": c, "target": targets.get(c)} for c in expected])
    assert [(v["show"], v["kind"], v["message"]) for v in got] == [("window", "エラー", m) for m in expected.values()]


def test_UT_1588_窓にしないエラーと移った先の注意(call):
    got = view(call, {"code": "DUPLICATE_REQUEST"}, {"code": "RESULT_LIMIT_OVER", "on": "search"},
               {"code": "UNAUTHENTICATED"}, {"code": "PASSWORD_CHANGE_REQUIRED"})
    assert [(v["show"], v["kind"], v["message"]) for v in got] == [
        ("window", "注意", "MSG-C03"), ("list", "注意", "MSG-C08"), ("login", "注意", "MSG-C06"),
        ("password", "注意", "MSG-C19")]


def test_UT_1589_表に無いコードと返事なしはC17でコードを出さない(call):
    got = view(call, {"code": "INTERNAL_ERROR"}, {"code": "UNKNOWN_CODE"}, {"code": None}, {"code": None, "noReply": True})
    assert [(v["show"], v["kind"], v["message"]) for v in got] == [("window", "エラー", "MSG-C17")] * 4
    assert all("UNKNOWN_CODE" not in str(v) for v in got)


def test_UT_1590_画面のメッセージがあればそれを出す(call):
    [got] = view(call, {"code": "ROLE_NOT_ALLOWED", "own": {"ROLE_NOT_ALLOWED": {"id": "MSG-09", "kind": "エラー"}}})
    assert (got["show"], got["kind"], got["message"]) == ("window", "エラー", "MSG-09")


def test_UT_1607_サーバーのエラーごとの戻り先(call):
    expected = {
        "VERSION_CONFLICT": RELOAD, "IDEMPOTENCY_KEY_MISMATCH": RELOAD, "DUPLICATE_KEY": "ログイン ID",
        "MASTER_NOT_FOUND": "ログイン ID", "LOCK_TIMEOUT": BUTTON, "OPERATION_LOG_FAILED": BUTTON,
        "DUPLICATE_REQUEST": BUTTON, "FORBIDDEN": BUTTON, "REPORT_OUTPUT_FAILED": BUTTON, "INTERNAL_ERROR": BUTTON}
    got = back(call, *[{"code": c, "before": BUTTON, "codeField": "ログイン ID"} for c in expected])
    assert dict(zip(expected, got, strict=True)) == expected


def test_UT_1608_画面ごとの業務のエラーの戻り先(call):
    cases = (("SC-22", "ROLE_NOT_ALLOWED", "役割の選択"), ("SC-22", "MAIL_NOT_REGISTERED", "メールアドレス"),
             ("SC-08", "NOT_PENDING_APPROVAL", RELOAD), ("SC-08", "PRICE_NOT_EDITABLE", "契約単価を変更"),
             ("SC-32", "CURRENT_PASSWORD_MISMATCH", "今のパスワード"))
    before = {"SC-08": "契約単価を変更"}
    got = back(call, *[{"screen": s, "code": c, "before": before.get(s, BUTTON)} for s, c, _ in cases])
    assert got == [to for *_, to in cases]


def test_UT_1609_画面を移ったら移った先の最初の欄(call):
    got = back(call, *[{"kind": "注意", "code": c, "before": "メールアドレス"}
                       for c in ("UNAUTHENTICATED", "PASSWORD_CHANGE_REQUIRED")])
    assert got == ["ログイン ID", "今のパスワード"]


def test_UT_1610_画面を開いたときのエラーは案内の画面へ移る(call):
    codes = ("FORBIDDEN", "NOT_FOUND", "INTERNAL_ERROR", "UNKNOWN_CODE", None)
    got = view(call, *[{"code": c, "on": "open", "noReply": c is None} for c in codes])
    assert [v["show"] for v in got] == ["guide"] * 5
    assert [v["message"] for v in got] == ["MSG-C05", "SC-33 MSG-01"] + ["MSG-C17"] * 3


@pytest.mark.parametrize("on,show", [("input", "field"), ("action", "window")])
def test_UT_1611_マスタに無いコードは入力の途中なら欄の下だけ(call, on, show):
    [got] = view(call, {"code": "MASTER_NOT_FOUND", "on": on, "target": "医療機関"})
    assert (got["show"], got["message"], got["field"]) == (show, "MSG-C22", "医療機関")


def test_UT_1612_CSVの上限は注意の窓で画面の文を出す(call):
    [got] = view(call, {"code": "RESULT_LIMIT_OVER", "own": {"RESULT_LIMIT_OVER": {"id": "MSG-04", "kind": "注意"}}})
    assert (got["show"], got["kind"], got["message"]) == ("window", "注意", "MSG-04")


def test_UT_1613_対象を渡さなくても例外にせずC17を出す(call):
    [got] = view(call, {"code": "DUPLICATE_KEY", "target": None})
    assert (got["show"], got["kind"], got["message"]) == ("window", "エラー", "MSG-C17")


def test_UT_1628_画面と区分で替わる戻り先(call):
    csv = "操作記録の CSV を出す"
    got = back(call, {"screen": "SC-23", "kind": "注意", "code": "RESULT_LIMIT_OVER", "before": csv},
               *[{"code": "VALIDATION_ERROR", "before": "利用者を再開", "errors": [], "userType": t} for t in ("社員", "医療機関担当者")],
               {"code": "NOT_FOUND", "before": BUTTON, "own": True})
    assert got == [csv, "在籍状態", "担当状態", "一覧"]


def test_UT_1629_開いていないタブとほかの条件は開いてから戻る(call):
    tabs = ["基本", "Web 注文と EDI", "請求の設定", "与信限度", "販売許可", "90 日未満の了承", "納品先"]
    basic, closing, place = ({"field": "医療機関名", "in": "基本"}, {"field": "請求先", "in": "請求の設定"},
                             {"field": "納品先名", "in": "納品先"})
    cycle = {"field": "締め日区分", "in": "請求の設定"}
    wrong = {"code": "VALIDATION_ERROR", "screen": "SC-06", "before": "医療機関を登録", "order": tabs}
    got = returned(
        call, {**wrong, "opened": ["基本"], "errors": [closing, cycle]}, {**wrong, "opened": ["基本"], "errors": [closing, basic]},
        {**wrong, "screen": "SC-22", "order": ["ほかの条件"], "opened": [],
         "errors": [{"field": "最終ログイン日時（から）", "in": "ほかの条件"}]},
        {**wrong, "opened": ["納品先"], "errors": [place, closing]})
    assert got == [{"to": "請求先", "open": "請求の設定"}, {"to": "医療機関名", "open": None},
                   {"to": "最終ログイン日時（から）", "open": "ほかの条件"}, {"to": "請求先", "open": "請求の設定"}]


def test_UT_1630_画面を移った後は移った先の最初のボタンか欄(call):
    got = back(call, {"kind": "注意", "screen": "SC-11", "movedTo": "SC-14", "before": "ログイン"},
               {"kind": "完了", "screen": "SC-32", "movedTo": "SC-14", "before": "パスワードを変更"},
               {"kind": "注意", "screen": "SC-11", "movedTo": "SC-32", "before": "ログイン"})
    assert got == ["メニューの最初のボタン"] * 2 + ["今のパスワード"]
