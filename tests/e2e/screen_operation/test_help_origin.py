"""ヘルプ・問合せ窓口は、開いた元の画面の使い方を初めに出す（SC-34 の「画面の一覧」）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import CLERK, CONTACT, IT, SCREENS, URLS, bottom_bar, button, field, route

WHO = {"情報システム部": IT, "営業事務": CLERK, "医療機関担当者": CONTACT}


@pytest.mark.e2e
@scenario("sales/screen_operation.feature", "ヘルプを開くと、開いた元の画面の使い方が初めに出る")
def test_元の画面の使い方が初めに出る():
    pass


@given(parsers.re("(?P<who>情報システム部|営業事務|医療機関担当者)が(?P<screen>.+)の画面を開いている"))
def _opened(sign_in, work, who, screen):
    work.side = "portal" if who == "医療機関担当者" else "internal"
    page = sign_in(WHO[who], "SC-15" if work.side == "portal" else "SC-14", side=work.side)
    page.goto(URLS[work.side] + ("/mada-nai-gamen" if screen == "エラー案内" else route(SCREENS[screen])))
    expect(page.get_by_role("heading", level=1)).to_have_text(screen)
    page.wait_for_load_state("networkidle")


@when(parsers.re("その人が(?P<entrance>F1|上の帯|下の帯)からヘルプを開く"))
def _open_help(work, entrance):
    if entrance == "下の帯":       # 医療機関向けのエラー案内は、同じタブで開く
        button(bottom_bar(work.page), "ヘルプ・問合せ窓口").click()
        work.help = work.page
        return
    with work.page.context.expect_page() as opened:
        if entrance == "F1":
            work.page.keyboard.press("F1")
        else:
            work.page.get_by_role("banner").get_by_role("link", name="ヘルプ・問合せ窓口").click()
    work.help = opened.value


@then(parsers.re("ヘルプの画面の一覧で(?P<screen>.+)が選ばれ、その使い方が出ている"))
def _chosen(work, screen):
    page = work.help
    expect(page).to_have_url(URLS[work.side] + route("SC-34"))
    expect(field(page, "画面の一覧").locator("option:checked")).to_have_text(screen)
    expect(page.get_by_role("heading", name=f"{screen}の使い方", exact=True)).to_be_visible()


@pytest.mark.e2e
def test_SC34_読み直しても元の画面が選ばれている(sign_in):
    page = sign_in(IT, "SC-22")
    page.wait_for_load_state("networkidle")
    with page.context.expect_page() as opened:
        page.keyboard.press("F1")
    tab = opened.value
    chosen = field(tab, "画面の一覧").locator("option:checked")
    expect(chosen).to_have_text("利用者・権限管理")
    tab.reload()
    expect(chosen).to_have_text("利用者・権限管理")
