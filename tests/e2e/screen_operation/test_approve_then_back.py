"""契約単価を承認した後の、途中まで入れた差し戻し理由（SC-08。DC-250）。"""
from __future__ import annotations

import re

from playwright.sync_api import expect
from pytest_bdd import given, then, when

from e2e_screen_operation_kit import button, press, window, windows
from test_tab_input_kept import bind, enter, page_of
from test_working_fields import CONTRACT

LIST = r"/api/internal/contract-prices\?"


@bind("承認した後は、途中まで入れた差し戻し理由を捨ててよいかを聞かない")
def test_承認した後は聞かない():
    pass


@given("営業所長が契約単価登録で差し戻し理由を途中まで入れた後に、承認している")
def _approved(sign_in, work):
    row = dict(CONTRACT)

    def approve(_):
        row.update(approval_status="承認", version=2)
        return 200, {}

    def install(server):
        server.on("GET", LIST, lambda _: page_of([row]))
        server.on("POST", r"/approve$", approve)

    page, _ = enter(sign_in, "営業所長", "/sc-08?institution=H0001&product=P0000001&from=2027-04-01", install)
    page.get_by_role("textbox", name="差し戻し理由").fill("書きかけ")
    press(page, "F9")
    button(windows(page), "はい（承認する）").click()
    expect(window(page, "完了")).to_contain_text("承認しました")
    button(windows(page), "閉じる").click()


@when("営業所長が一覧へ戻る")
def _back(work):
    button(work.page, "一覧へ戻る").click()


@then("確認の窓は出ずに、マスタ一覧の画面に移る")
def _moved(work):
    expect(work.page).to_have_url(re.compile("/sc-21$"))
    expect(windows(work.page)).to_have_count(0)
