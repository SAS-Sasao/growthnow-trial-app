"""「メニュー」（順 5）。「機能が全部使えるときは…」は、まだ無い画面を作る周（順 7）で足す。"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import CONTACT, IT, LOGINS, SCREENS, URLS, route

FEATURE = "sales/screen_operation.feature"
CATEGORIES = ("受注", "在庫と回収", "請求", "帳票とマスタ", "管理", "本人", "注文", "預託在庫", "請求書")
PHONE = {"viewport": {"width": 390, "height": 844}, "has_touch": True, "is_mobile": True}


def bind(name):
    return lambda fn: pytest.mark.e2e(scenario(FEATURE, name)(fn))


@bind("メニューは、役割で使える機能を分類ごとに全部出す")
def test_分類ごとに全部出す():
    pass


@bind("まだ使えない画面のボタンは、準備中で押せない")
def test_準備中():
    pass


@bind("よく使う機能は、役割ごとに決めた並びのうち、使える機能だけが出る")
def test_よく使う機能():
    pass


@bind("矢印のキーでボタンを選び、Enter で開く")
def test_矢印のキー():
    pass


@bind("携帯の幅のメニューは、ボタンが 1 列に並ぶ")
def test_携帯の幅():
    pass


def category(page, name):
    """分類の行。名前とボタンの組（PA-24）。"""
    main = page.get_by_role("main")
    return main.get_by_role("group", name=name, exact=True).or_(
        main.get_by_role("row").filter(has=page.get_by_role("rowheader", name=name, exact=True)))


def entries(scope):
    return scope.get_by_role("link").or_(scope.get_by_role("button"))


def entry_of(scope, name):
    """「準備中」が添えてあってもよい、機能のボタン。"""
    pattern = re.compile("^" + re.escape(name) + r"\s*(準備中)?$")
    return scope.get_by_role("link", name=pattern).or_(scope.get_by_role("button", name=pattern))


@given(parsers.re(r"(?P<names>.+)の画面はまだ使えない"))
def _not_ready(work, names):
    work.not_ready = [SCREENS[name] for name in names.split("、")]


@given("情報システム部がメニューを開いている")
def _opened(sign_in):
    sign_in(IT, "SC-14")


@when(parsers.re(rf"(?P<role>{'|'.join(LOGINS)})がメニューを開く"))
def _open(sign_in, role):
    sign_in(LOGINS[role], "SC-14")


@then("分類「帳票とマスタ」「管理」「本人」がこの順に並ぶ")
def _categories(work):
    expect(category(work.page, "本人")).to_be_visible()
    shown = [(category(work.page, n).bounding_box()["y"], n) for n in CATEGORIES if category(work.page, n).count()]
    assert [n for _, n in sorted(shown)] == ["帳票とマスタ", "管理", "本人"]


@then("「管理」の行に、利用者・権限管理、操作記録照会、送信エラー一覧、営業日カレンダー登録が並ぶ")
def _admin_row(work):
    texts = [re.sub(r"\s*準備中$", "", t.strip()) for t in entries(category(work.page, "管理")).all_inner_texts()]
    assert texts == ["利用者・権限管理", "操作記録照会", "送信エラー一覧", "営業日カレンダー登録"]


@then("使う権限の無い受注登録は出ない")
def _not_allowed(work):
    expect(entry_of(work.page.get_by_role("main"), "受注登録")).to_have_count(0)


@when("情報システム部が送信エラー一覧を押す")
def _press_waiting(work):
    entry_of(category(work.page, "管理"), "送信エラー一覧").click(force=True)


@then("メニューの画面のままである")
def _still_menu(work):
    work.page.wait_for_load_state("networkidle")
    expect(work.page).to_have_url(URLS["internal"] + route("SC-14"))


@then("送信エラー一覧のボタンに「準備中」が出ている")
def _waiting(work):
    target = entry_of(category(work.page, "管理"), "送信エラー一覧")
    expect(target).to_contain_text("準備中")
    expect(target).to_be_disabled()


@then(parsers.parse("よく使う機能に{names}がこの順に並ぶ"))
def _favorites(work, names):
    area = work.page.get_by_role("region", name="よく使う機能", exact=True)
    expect(area).to_be_visible()
    assert [t.strip() for t in entries(area).all_inner_texts()] == names.split("、")


@given("情報システム部がメニューを開き、「管理」の利用者・権限管理が選ばれている")
def _on_users(sign_in):
    page = sign_in(IT, "SC-14")
    target = entry_of(category(page, "管理"), "利用者・権限管理")
    target.focus()
    expect(target).to_be_focused()


@when("情報システム部が右の矢印のキーを押してから Enter を押す")
def _right_enter(work):
    work.page.keyboard.press("ArrowRight")
    work.page.keyboard.press("Enter")


@then("操作記録照会の画面に移る")
def _logs(work):
    expect(work.page).to_have_url(URLS["internal"] + route("SC-23"))


@when("医療機関担当者がスマートフォンでメニューを開く")
def _phone(sign_in):
    sign_in(CONTACT, "SC-15", "portal", **PHONE)


@then("分類の名前の下に、ボタンが 1 列に並ぶ")
def _one_column(work):
    for name in ("注文", "本人"):
        area = category(work.page, name)
        expect(area).to_be_visible()
        title = area.get_by_text(name, exact=True).first.bounding_box()
        boxes = [b.bounding_box() for b in entries(area).all()]
        assert len(boxes) == 2 and len({round(b["x"]) for b in boxes}) == 1, boxes
        assert title["y"] + title["height"] <= boxes[0]["y"] + 1 and boxes[0]["y"] + boxes[0]["height"] <= boxes[1]["y"] + 1, (title, boxes)


@then("どのボタンの高さも 44px 以上である")
def _tall(work):
    for name in ("注文", "本人"):
        for target in entries(category(work.page, name)).all():
            assert target.bounding_box()["height"] >= 44, target.inner_text()


@then("画面の全体は横に送れない")
def _no_side(work):
    assert work.page.evaluate("document.scrollingElement.scrollWidth <= document.scrollingElement.clientWidth")
