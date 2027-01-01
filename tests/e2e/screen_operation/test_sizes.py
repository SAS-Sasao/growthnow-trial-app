"""「画面に収まること」のうち、字と押す所の大きさ（順 1）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect
from pytest_bdd import parsers, scenario, then, when

from e2e_screen_operation_kit import CLERK, CONTACT, PC, button

DEVICES = {
    "パソコン": PC,
    "スマートフォン": {"viewport": {"width": 390, "height": 844}, "has_touch": True, "is_mobile": True},
    "タブレット": {"viewport": {"width": 820, "height": 1180}, "has_touch": True, "is_mobile": True},
}


@pytest.mark.e2e
@scenario("sales/screen_operation.feature", "字と押す所の大きさは、パソコンでは同じで、携帯の幅と指で触る端末だけ大きい")
def test_字と押す所の大きさ():
    pass


@when(parsers.re(r"(?P<who>営業事務|医療機関担当者)が(?P<device>パソコン|スマートフォン|タブレット)でパスワード変更の画面を開く"))
def _open(sign_in, who, device):
    login, side = (CLERK, "internal") if who == "営業事務" else (CONTACT, "portal")
    page = sign_in(login, "SC-32", side, **DEVICES[device])
    expect(button(page, "パスワードを変更")).to_be_visible()


@then(parsers.parse("本文の字の大きさは{size}である"))
def _font(work, size):
    expect(work.page.get_by_role("main")).to_have_css("font-size", size)


@then(parsers.parse("主な操作のボタンの高さは{height:d}px以上である"))
def _height(work, height):
    assert button(work.page, "パスワードを変更").bounding_box()["height"] >= height
