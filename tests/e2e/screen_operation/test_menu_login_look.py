"""メニューの枠の伸び方と、ログイン・パスワードの箱の形（SC-11・14・31・32）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, scenario, then, when

from e2e_screen_operation_kit import CONTACT, IT, PC, URLS, button, field, route, window

FEATURE = "sales/screen_operation.feature"
PHONE = {"viewport": {"width": 390, "height": 844}, "has_touch": True, "is_mobile": True}
# 情報システム部が使える画面（3 つの分類だけが出る）
SCREENS = ["SC-14", "SC-21", "SC-22", "SC-23", "SC-30", "SC-32", "SC-33", "SC-34", "SC-35"]
TIP = "矢印のキーで選ぶ・Enter で開く"


@pytest.mark.e2e
@scenario(FEATURE, "メニューの枠は、機能が少なくても下の帯のすぐ上まで伸びる")
def test_メニューの枠が伸びる():
    pass


@pytest.mark.e2e
@scenario(FEATURE, "ログインとパスワードの画面は、箱の見出しの大きさと左右の余白が同じである")
def test_箱の形が同じ():
    pass


@pytest.mark.e2e
@scenario(FEATURE, "携帯の幅のログインは、ボタンが箱の幅いっぱいになる")
def test_携帯のログイン():
    pass


# ---------------------------------------------------------------- メニュー
def frames(page):
    """知らせ・分類の行の枠・よく使う機能の枠・下の帯の、上と下の端。"""
    row = page.get_by_role("group", name="本人", exact=True)
    found = {"分類": row.locator(".."), "よく使う機能": page.get_by_role("region", name="よく使う機能", exact=True),
             "知らせ": page.get_by_role("region", name="知らせ", exact=True), "下の帯": page.get_by_role("group", name="操作", exact=True)}
    boxes = {name: part.bounding_box() for name, part in found.items() if part.count()}
    return {name: (box["y"], box["y"] + box["height"]) for name, box in boxes.items()}


@given("情報システム部に販売許可の期限の知らせがある")
def _noticed(new_page, work):
    work.notices = {"expiring_licenses": 2}


@when("情報システム部がメニューを開く")
def _open(sign_in, work):
    page = sign_in(IT, "SC-14")

    def me(call):
        answer = call.fetch()
        call.fulfill(response=answer, json={**answer.json(), "screens": SCREENS})

    page.route("**/api/internal/me", me)
    page.route("**/api/internal/menu-notices", lambda call: call.fulfill(status=200, json=work.notices))
    page.reload()
    expect(page.get_by_role("region", name="知らせ", exact=True)).to_be_visible()


@then("分類の行の枠とよく使う機能の枠が、下の帯のすぐ上まである")
def _to_bar(work):
    at = frames(work.page)
    for name in ("分類", "よく使う機能"):
        assert abs(at["下の帯"][0] - at[name][1] - 12) <= 1, at


@then("よく使う機能の枠は、知らせの行と同じ高さから始まる")
def _same_top(work):
    at = frames(work.page)
    assert abs(at["知らせ"][0] - at["よく使う機能"][0]) <= 1, at


@then(f"下の帯の右に「{TIP}」が出る")
def _tip(work):
    expect(work.page.get_by_role("group", name="操作", exact=True).get_by_text(TIP, exact=True)).to_be_visible()


@pytest.mark.e2e
def test_医療機関向けは画面の下の端の近くまで伸びる(sign_in):
    page = sign_in(CONTACT, "SC-15", "portal")
    bottom = frames(page)["分類"][1]
    assert abs(page.viewport_size["height"] - bottom - 12) <= 1, bottom


# ---------------------------------------------------------------- 箱
def shape(page):
    """箱の見出しの字の大きさと、箱の端から最初の欄までの左右の余白。"""
    form = page.get_by_role("main").locator("form")
    expect(form).to_be_visible()
    return form.evaluate("""form => {
      const [box, field] = [form, form.querySelector('input').closest('form > * > *')].map(e => e.getBoundingClientRect());
      const line = parseFloat(getComputedStyle(form).borderLeftWidth);
      return { size: getComputedStyle(form.querySelector('h1, h2')).fontSize,
               left: Math.round(field.left - box.left - line), right: Math.round(box.right - field.right - line) } }""")


@when("ログインとパスワード変更とパスワード再設定の画面を開く")
def _three(new_page, sign_in, work):
    before = new_page(**PC)
    work.shapes = {}
    for screen in ("SC-11", "SC-31"):
        before.goto(URLS["internal"] + route(screen))
        work.shapes[screen] = shape(before)
    work.shapes["SC-32"] = shape(sign_in(IT, "SC-32"))


@then("箱の見出しの字の大きさが、どれも 20px である")
def _sizes(work):
    assert {name: s["size"] for name, s in work.shapes.items()} == dict.fromkeys(work.shapes, "20px")


@then("箱の左右の余白が、どれも 24px である")
def _sides(work):
    assert {name: (s["left"], s["right"]) for name, s in work.shapes.items()} == dict.fromkeys(work.shapes, (24, 24))


@when("医療機関担当者がスマートフォンでログインの画面を開く")
def _phone(new_page, work):
    work.page = new_page(**PHONE)
    work.page.goto(URLS["portal"] + route("SC-11"))


@then("ログインのボタンと入力の欄の幅が同じである")
def _wide(work):
    a, b = button(work.page, "ログイン").bounding_box(), field(work.page, "ログイン ID").bounding_box()
    assert (round(a["x"]), round(a["width"])) == (round(b["x"]), round(b["width"]))


@then("「パスワードを忘れた方」がボタンの下の中央にある")
def _below(work):
    a = button(work.page, "ログイン").bounding_box()
    handle = work.page.get_by_role("link", name="パスワードを忘れた方", exact=True)
    box = handle.evaluate("e => { const r = document.createRange(); r.selectNodeContents(e); const b = r.getBoundingClientRect(); return [b.x, b.y, b.width] }")
    assert box[1] >= a["y"] + a["height"] and abs(box[0] + box[2] / 2 - a["x"] - a["width"] / 2) <= 1, (a, box)


@pytest.mark.e2e
@pytest.mark.parametrize("size", [PC, PHONE], ids=["1366", "390"])
def test_失敗の文が残っても箱は動かない(new_page, size):
    page = new_page(**size)
    page.goto(URLS["portal"] + route("SC-11"))
    form = page.get_by_role("main").locator("form")
    before = form.bounding_box()
    # 一番長い文（続けて失敗したとき）
    page.goto(f"{URLS['portal']}{route('SC-11')}?reason=PASSWORD_LOCKED")
    button(window(page, "エラー"), "閉じる").click()
    expect(form.get_by_text("15 分間ログインできません")).to_be_visible()
    assert form.bounding_box() == before
