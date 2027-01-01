"""「ログイン」（順 5）。"""
from __future__ import annotations


import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import PC, SCREENS, URLS, base, button, field, route

FEATURE = "sales/screen_operation.feature"
SHOW, HIDE = "パスワードを表示", "パスワードを隠す"
TYPED = "machigai-no-atai-1"      # 架空の、合わないパスワード


def bind(name):
    return lambda fn: pytest.mark.e2e(scenario(FEATURE, name)(fn))


@bind("ログインの入力の箱は画面の中央にあり、社内と医療機関で同じ形である")
def test_箱は中央():
    pass


@bind("目のアイコンで、入れたパスワードを見て確かめられる")
def test_目のアイコンで見る():
    pass


@bind("もう一度押すと、パスワードが伏せ字に戻る")
def test_もう一度押すと伏せ字():
    pass


@bind("ログインに失敗すると、パスワードは伏せ字に戻る")
def test_失敗すると伏せ字():
    pass


@bind("目のアイコンは、パスワードを決め直す画面の全部の欄にある")
def test_全部の欄にある():
    pass


@bind("ログインの画面では、パスワードの欄で Enter を押すとログインできる")
def test_Enterでログイン():
    pass


@bind("ログインの前の画面には、キーの帯とヘルプの入口を出さない")
def test_ログインの前は帯とヘルプを出さない():
    pass


def eye(page, name, label):
    """欄の右の端の中にある目のアイコン。"""
    box = field(page, name).bounding_box()
    for icon in page.get_by_role("button", name=label, exact=True).all():
        at = icon.bounding_box()
        middle = at["y"] + at["height"] / 2
        if box["y"] <= middle <= box["y"] + box["height"] and at["x"] + at["width"] <= box["x"] + box["width"] + 1 \
                and at["x"] >= box["x"] + box["width"] / 2:
            return icon
    raise AssertionError(f"{name}の欄の右の端の中に「{label}」のアイコンが無い")


@when("社内向けと医療機関向けのログインの画面を同じ大きさの画面で開く")
def _both(new_page, work):
    work.sides = {}
    for side in ("internal", "portal"):
        page = new_page(**PC)
        page.goto(URLS[side] + route("SC-11"))
        expect(button(page, "ログイン")).to_be_visible()
        parts = {"箱": page.get_by_role("form", name="ログイン"), "ログイン ID": field(page, "ログイン ID"),
                 "パスワード": field(page, "パスワード"), "ログイン": button(page, "ログイン")}
        work.sides[side] = {name: part.bounding_box() for name, part in parts.items()}


@then("どちらも入力の箱が画面の中央にある")
def _center(work):
    size = PC["viewport"]
    for side, parts in work.sides.items():
        box = parts["箱"]
        assert abs(box["x"] + box["width"] / 2 - size["width"] / 2) <= 2, (side, box)
        assert abs(box["y"] + box["height"] / 2 - size["height"] / 2) <= 24, (side, box)


@then("欄とボタンの位置と大きさが同じである")
def _same(work):
    assert work.sides["internal"] == work.sides["portal"]


@given("情報システム部がログインの画面でパスワードを入れている")
def _typing(make_user, new_page, work):
    user = make_user(["IT_ADMIN"], ready=False, name="架空 目")
    work.page = new_page(**PC)
    work.page.goto(URLS["internal"] + route("SC-11"))
    field(work.page, "ログイン ID").fill(user.login_id)
    field(work.page, "パスワード").fill(TYPED)


@when("情報システム部がパスワードの欄の右の端の目のアイコンを押す")
def _show(work):
    eye(work.page, "パスワード", SHOW).click()


@then("入れたパスワードが文字で見える")
def _seen(work):
    expect(field(work.page, "パスワード")).to_have_attribute("type", "text")
    expect(field(work.page, "パスワード")).to_have_value(TYPED)


@then(parsers.parse("アイコンの名前が「{name}」に変わる"))
def _renamed(work, name):
    eye(work.page, "パスワード", name)


@given("情報システム部がログインの画面で、入れたパスワードを文字で見ている")
@given("情報システム部がログインの画面で、誤ったパスワードを文字で見ている")
def _seeing(make_user, new_page, work):
    _typing(make_user, new_page, work)
    _show(work)
    _seen(work)


@when("情報システム部がパスワードの欄の目のアイコンを押す")
def _hide(work):
    eye(work.page, "パスワード", HIDE).click()


@then("入れたパスワードが伏せ字になる")
def _masked(work):
    expect(field(work.page, "パスワード")).to_have_attribute("type", "password")


@then("入れた文字の数は変わらない")
def _length(work):
    assert len(field(work.page, "パスワード").input_value()) == len(TYPED)


@when("情報システム部がログインする")
def _login(work):
    with work.page.expect_response(lambda r: r.url.endswith("/api/auth/local/login")):
        button(work.page, "ログイン").click()


@then("パスワードの欄は伏せ字の表示になっている")
def _back_to_mask(work):
    expect(field(work.page, "パスワード")).to_have_attribute("type", "password")
    expect(work.page.get_by_role("button", name=HIDE, exact=True)).to_have_count(0)


@when(parsers.re(r"情報システム部が(?P<screen>パスワード再設定|パスワード変更)の画面を開く"))
def _password_screen(make_user, new_api, sign_in, new_page, work, screen):
    user = make_user(["IT_ADMIN"], name="架空 再設定")
    if screen == "パスワード変更":
        sign_in(None, SCREENS[screen], user=user)
        return
    done = new_api("internal").call("POST", "/api/auth/password-reset", {"login_id": user.login_id})
    assert done.ok, (done.status, done.text())
    work.page = new_page(**PC)
    work.page.goto(base.reset_link(user.login_id))      # 新しいパスワードの欄は、メールのリンクから開いたときに出る


@then(parsers.parse("{names}の右の端に「パスワードを表示」のアイコンがある"))
def _every_eye(work, names):
    work.names = names.split("、")
    for name in work.names:
        expect(field(work.page, name)).to_be_visible()
        eye(work.page, name, SHOW)


@then("どの欄も伏せ字の表示になっている")
def _every_mask(work):
    for name in work.names:
        expect(field(work.page, name)).to_have_attribute("type", "password")


@given("情報システム部がログインの画面でログイン ID とパスワードを入れている")
def _filled_login(make_user, new_page, work):
    user = make_user(["IT_ADMIN"], name="架空 送信")
    work.page = new_page(**PC)
    work.page.goto(URLS["internal"] + route("SC-11"))
    field(work.page, "ログイン ID").fill(user.login_id)
    field(work.page, "パスワード").fill(user.password)


@when("情報システム部がパスワードの欄で Enter を押す")
def _enter(work):
    field(work.page, "パスワード").press("Enter")


@then("情報システム部のメニューの画面に移る")
def _own_menu(work):
    expect(work.page).to_have_url(URLS["internal"] + route("SC-14"))
    expect(work.page.get_by_role("heading", level=1)).to_have_text("メニュー（社内）")


@then("下の端にキーの帯が出ていない")
def _no_key_bar(work):
    expect(work.page.get_by_role("group", name="操作", exact=True)).to_have_count(0)
    expect(work.page.locator("[aria-keyshortcuts]")).to_have_count(0)


@then("ヘルプ・問合せ窓口の入口が出ていない")
def _no_help(work):
    expect(work.page.get_by_role("link", name="ヘルプ・問合せ窓口")).to_have_count(0)
    expect(work.page.get_by_role("button", name="ヘルプ・問合せ窓口")).to_have_count(0)


@then("F1 を押しても、画面は変わらず、新しいタブも開かない")
def _f1(work):
    before, heading = work.page.url, work.page.get_by_role("heading", level=1).inner_text()
    # 画面の側がブラウザの動き（ヘルプを開く）を止めたかを、押したキーの印で見る
    work.page.evaluate("addEventListener('keydown', e => { window.f1Stopped = e.defaultPrevented })")
    work.page.keyboard.press("F1")
    work.page.wait_for_load_state("networkidle")
    assert work.page.evaluate("window.f1Stopped") is True, "F1 のブラウザの動きを止めていない"
    assert len(work.page.context.pages) == 1
    expect(work.page).to_have_url(before)
    expect(work.page.get_by_role("heading", level=1)).to_have_text(heading)
