"""「与信限度額は、カンマ付きでも全角でも入れられ、数字だけで送る」（PA-15。DC-254）。"""
from __future__ import annotations

import types

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, then, when

from e2e_screen_operation_kit import field, press, window
from test_tab_input_kept import INSTITUTION, bind, enter, open_tab, page_of, panel
from test_working_fields import BILLING


@bind("与信限度額は、カンマ付きでも全角でも入れられ、数字だけで送る")
def test_カンマ付きと全角を受ける():
    pass


@given("経理が与信限度のタブを開いている", target_fixture="limit")
def _limit(sign_in):
    def install(server):
        server.on("GET", r"/api/internal/institutions/H0001$", (200, {**INSTITUTION, "credit_limit": {"credit_limit": 1000, "version": 1}}))
        server.on("GET", r"/api/internal/billing-parties/B0001$", (200, BILLING))      # 「基本」のタブの請求先の名前
        server.on("GET", r"/api/internal/billing-parties\?", page_of([BILLING]))
        server.on("PUT", r"/credit-limit$", (200, {}))

    page, server = enter(sign_in, "経理", "/sc-06?code=H0001", install)
    open_tab(page, "与信限度")
    return types.SimpleNamespace(page=page, server=server, box=field(panel(page, "与信限度"), "与信限度額"))


def type_in(limit, text):
    """1 字ずつ打つ。打った字は、欄にいる間はそのまま残る。"""
    limit.box.focus()
    limit.page.keyboard.press("Control+A")
    limit.page.keyboard.type(text)
    expect(limit.box).to_have_value(text)


@when(parsers.re(r"経理が与信限度額に「(?P<text>.+)」を入れて F9 を押す"))
def _type(limit, text):
    type_in(limit, text)
    press(limit.page, "F9")


@then(parsers.re(r"(?P<sent>\d+) が送られ、完了の窓が出る"))
def _sent(limit, sent):
    expect(window(limit.page, "完了")).to_be_visible()
    assert [body["credit_limit"] for _, _, body in limit.server.sent("PUT")] == [int(sent)]


@pytest.mark.e2e
def test_欄を離れると_そろえた形で出る(sign_in):
    limit = _limit(sign_in)
    type_in(limit, "５０，０００，０００")
    limit.box.press("Tab")
    expect(limit.box).to_have_value("50,000,000")


@pytest.mark.e2e
def test_カンマを打つ途中は誤りにせず_桁の合わないまま離れたら誤りにする(sign_in):
    limit = _limit(sign_in)
    type_in(limit, "5,00")
    expect(limit.box).not_to_have_attribute("aria-invalid", "true")
    limit.box.press("Tab")
    expect(limit.box).to_have_value("5,00")
    expect(limit.box).to_have_attribute("aria-invalid", "true")
    press(limit.page, "F9")
    expect(window(limit.page, "エラー")).to_be_visible()
    assert limit.server.sent("PUT") == []


@pytest.mark.e2e
def test_カンマを打つ途中で保存したら_誤りの窓に欄の名前が出る(sign_in):
    limit = _limit(sign_in)
    type_in(limit, "1,00")
    press(limit.page, "F9")
    expect(window(limit.page, "エラー").get_by_role("listitem")).to_have_text(["与信限度額: 半角の数字で入れてください。"])
    assert limit.server.sent("PUT") == []
