"""金額を円の整数で入れる欄（与信限度額）の、3 桁ごとのカンマ（PA-15）。"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import LOGINS, URLS, button, field


@pytest.mark.e2e
@scenario("sales/screen_operation.feature", "与信限度額は、欄を離れると 3 桁ごとのカンマが付き、欄に入ると数字だけになる")
def test_カンマは欄を離れたときだけ():
    pass


def open_limit(sign_in):
    page = sign_in(LOGINS["経理"], "SC-14")
    page.goto(URLS["internal"] + "/sc-06?code=LOCAL001")
    page.get_by_role("tab", name=re.compile("^与信限度")).click()
    expect(field(page, "与信限度額")).to_be_visible()
    return page


@given("経理が医療機関マスタ登録の「与信限度」のタブを開いている")
def _limit(sign_in, work):
    work.page = open_limit(sign_in)


@when(parsers.parse("経理が与信限度額に「{amount}」を入れて、欄を離れる"))
def _type(work, amount):
    box = field(work.page, "与信限度額")
    box.click()
    work.page.keyboard.press("Control+A")
    work.page.keyboard.type(amount)
    expect(box).to_have_value(amount)          # 入れている間は数字だけ
    box.press("Tab")
    expect(box).not_to_be_focused()


@then(parsers.parse("与信限度額の欄は「{shown}」と出る"))
def _shown(work, shown):
    box = field(work.page, "与信限度額")
    expect(box).to_have_value(shown)
    expect(box).not_to_have_attribute("aria-invalid", "true")


@then(parsers.parse("もう一度欄に入ると「{raw}」と出る"))
def _again(work, raw):
    work.page.keyboard.press("Shift+Tab")
    box = field(work.page, "与信限度額")
    expect(box).to_be_focused()
    expect(box).to_have_value(raw)
    # Tab で入ったときは、ほかの欄と同じに全部が選ばれている
    assert box.evaluate("e => [e.selectionStart, e.selectionEnd]") == [0, len(raw)]


@then("設定すると、カンマの無い数で送られる")
def _sent(work):
    sent = []

    def keep(call):
        sent.append(call.request.post_data_json)
        call.fulfill(status=200, content_type="application/json", body="{}")

    work.page.route("**/credit-limit", keep)
    button(work.page, "与信限度を設定").click()
    expect(work.page.get_by_role("dialog")).to_be_visible()
    assert [s["credit_limit"] for s in sent] == [50000000]


@pytest.mark.e2e
@pytest.mark.parametrize("typed", ["12a", "-1", "1.5"])
def test_読めない値は入れたまま残す(sign_in, typed):
    page = open_limit(sign_in)
    box = field(page, "与信限度額")
    box.fill(typed)
    box.press("Tab")
    expect(box).to_have_value(typed)
    expect(box).to_have_attribute("aria-invalid", "true")


@pytest.mark.e2e
def test_窓を閉じて欄へ戻ったときも数字だけになる(sign_in):
    page = open_limit(sign_in)
    page.route("**/credit-limit", lambda call: call.fulfill(status=200, content_type="application/json", body="{}"))
    box = field(page, "与信限度額")
    box.fill("600000")
    page.keyboard.press("F9")
    expect(page.get_by_role("dialog")).to_be_visible()
    page.keyboard.press("Enter")
    expect(box).to_be_focused()
    expect(box).to_have_value(re.compile(r"^\d+$"))
    box.fill("700000")
    box.press("Tab")
    expect(box).to_have_value("700,000")
