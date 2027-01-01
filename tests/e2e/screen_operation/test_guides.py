"""案内の画面（SC-33・SC-34）と、本人の入力の画面（SC-31・SC-32）の形。画面の詳細の layout と events の分。"""
from __future__ import annotations

import pytest
from playwright.sync_api import Error, expect
from pytest_bdd import parsers, scenario, then, when

from e2e_screen_operation_kit import (CLERK, CONTACT, PC, SCREENS, URLS, bottom_bar, button, field, not_scrollable,
                                      nothing_covered, route)

LONG = "使い方の長い文です。" * 200      # 使い方の欄の上限（2000 字）


def box(page, title):
    """見出しが title の区画。外側の区画でなく、いちばん内側の物。"""
    return page.locator("main section").filter(has=page.get_by_role("heading", name=title, exact=True)).last


def centered(locator, width):
    at = locator.bounding_box()
    assert abs(at["width"] - width) <= 2, at
    assert abs(at["x"] + at["width"] / 2 - PC["viewport"]["width"] / 2) <= 2, at


@pytest.mark.e2e
def test_SC33_案内は幅760の箱に何が起きたか次にすること窓口の順で出す(sign_in):
    page = sign_in(CLERK, "SC-14")
    page.goto(URLS["internal"] + "/mada-nai-gamen")
    panel = box(page, "見つかりません")
    expect(panel).to_be_visible()
    centered(panel, 760)
    text = panel.inner_text()
    order = [text.index(word) for word in ("何が起きたか", "次にすること", "問合せの窓口")]
    assert order == sorted(order), text
    expect(panel.get_by_role("link")).to_have_count(0)
    expect(panel.get_by_role("button")).to_have_count(0)
    not_scrollable(page)


@pytest.mark.e2e
def test_SC33_ログインしていないときはログインに戻るを下の帯に出しEscで戻る(new_page):
    page = new_page(**PC)
    page.route("**/api/internal/me", lambda r: r.fulfill(
        status=500, content_type="application/problem+json", body='{"code": "INTERNAL_ERROR", "message": "-"}'))
    page.goto(URLS["internal"] + route("SC-14"))
    expect(box(page, "システムを利用できません")).to_be_visible()
    expect(button(bottom_bar(page), "ログインに戻る")).to_be_visible()
    # ログインの前はヘルプを開けないので、窓口は文で案内する
    expect(box(page, "システムを利用できません")).to_contain_text("社内の方は情報システム部へ、医療機関の方は担当の営業へご連絡ください")
    expect(page.get_by_role("link", name="ヘルプ・問合せ窓口")).to_have_count(0)
    expect(page.get_by_role("button", name="ヘルプ・問合せ窓口")).to_have_count(0)
    page.keyboard.press("Escape")
    expect(page).to_have_url(URLS["internal"] + route("SC-11"))


@pytest.mark.e2e
def test_SC33_医療機関向けは下の帯のボタンで同じタブに使い方を開く(sign_in):
    page = sign_in(CONTACT, "SC-15", side="portal")
    page.goto(URLS["portal"] + "/mada-nai-gamen")
    expect(box(page, "見つかりません")).to_be_visible()
    button(bottom_bar(page), "ヘルプ・問合せ窓口").click()
    expect(page).to_have_url(URLS["portal"] + route("SC-34"))
    assert len(page.context.pages) == 1


@pytest.mark.e2e
def test_SC34_使い方と窓口を左右に並べ長い文は箱の中を送る(sign_in):
    page = sign_in(CLERK, "SC-14")

    def long_usage(call):
        answer = call.fetch()
        body = answer.json()
        for screen in body["screens"]:
            screen["usage"] = LONG
        call.fulfill(response=answer, json=body)

    page.route("**/api/help", long_usage)
    page.goto(URLS["internal"] + route("SC-34"))
    usage = page.locator("main section").filter(has=page.get_by_role("heading", name="の使い方")).last
    contact = box(page, "問合せの窓口")
    expect(usage).to_be_visible()
    left, right = usage.bounding_box(), contact.bounding_box()
    assert left["x"] + left["width"] <= right["x"] and abs(left["y"] - right["y"]) <= 1, (left, right)
    assert usage.get_by_text(LONG).evaluate("""e => { for (let x = e; x; x = x.parentElement)
        if (/auto|scroll/.test(getComputedStyle(x).overflowY) && x.scrollHeight > x.clientHeight + 1) return x.tagName !== 'MAIN'; return false }""")
    not_scrollable(page)
    nothing_covered(page)


@pytest.mark.e2e
def test_SC34_新しいタブで開いたときは開いた画面へ戻るでタブを閉じる(sign_in):
    page = sign_in(CLERK, "SC-14")
    with page.context.expect_page() as opened:
        page.keyboard.press("F1")
    tab = opened.value
    back = button(tab.get_by_role("banner"), "開いた画面へ戻る")
    expect(back).to_be_visible()
    expect(tab).to_have_url(URLS["internal"] + route("SC-34"))
    with tab.expect_event("close"):
        try:
            tab.keyboard.press("Escape")
        except Error:
            # キーを押した所でタブが閉じると、押し終わりの返事を受けられない。閉じたことは下の期待で見る
            assert tab.is_closed()
    assert len(page.context.pages) == 1


@pytest.mark.e2e
@pytest.mark.parametrize("screen", ["SC-31", "SC-32"])
def test_本人の入力の箱は幅416で中央に置く(new_page, sign_in, screen):
    if screen == "SC-31":
        page = new_page(**PC)
        page.goto(URLS["internal"] + route(screen))
    else:
        page = sign_in(CLERK, screen)
    form = page.locator("main form")
    expect(form).to_be_visible()
    centered(form, 416)
    not_scrollable(page)
    nothing_covered(page)


@pytest.mark.e2e
@scenario("sales/screen_operation.feature", "医療機関の担当者も使う共通の画面は、携帯の幅で横に送らずに使える")
def test_携帯の幅の共通の画面():
    pass


@when(parsers.re(r"医療機関担当者が医療機関向けの(?P<screen>パスワード再設定|パスワード変更|エラー案内|ヘルプ・問合せ窓口)を開く"))
def _open_common(new_page, sign_in, work, screen):
    options = {"viewport": work.size, "has_touch": True, "is_mobile": True}
    if screen == "パスワード再設定":
        page = new_page(**options)
        page.goto(URLS["portal"] + route(SCREENS[screen]))
        expect(field(page, "ログイン ID")).to_be_visible()
    else:
        page = sign_in(CONTACT, "SC-15", side="portal", has_touch=True, is_mobile=True)
        page.goto(URLS["portal"] + ("/mada-nai-gamen" if screen == "エラー案内" else route(SCREENS[screen])))
    expect(page.get_by_role("heading", level=1)).to_have_text(screen)
    page.wait_for_load_state("networkidle")
    work.page = page


@then("画面の全体は横に送れない")
def _no_side_scroll(work):
    over = work.page.evaluate("document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth")
    assert over <= 0, over


@then("入力の欄とボタンは、横にはみ出さない")
def _inside_width(work):
    out = work.page.evaluate("""() => [...document.querySelectorAll('header button, header a[href], main input, main select, main button, main a[href]')]
        .filter(e => e.checkVisibility({ visibilityProperty: true })).filter(e => { const r = e.getBoundingClientRect();
        return r.width >= 2 && (r.left < -1 || r.right > innerWidth + 1) }).map(e => (e.textContent || e.tagName).trim())""")
    assert out == [], out
