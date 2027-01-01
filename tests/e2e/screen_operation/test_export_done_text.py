"""出力できた知らせは、英字と日本語の間を、ほかの文と同じに空ける（MSG-C18 の {対象} に「操作記録の CSV」を入れたとき。SC-23）。"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import button, IT


@pytest.mark.e2e
def test_操作記録のCSVを出した知らせの字の空け方(sign_in):
    page = sign_in(IT, "SC-23")
    page.route(re.compile(r"/api/internal/operation-logs\?.*format=csv"), lambda call: call.fulfill(status=200, content_type="text/csv", body="a\r\n"))
    button(page, "操作記録の CSV を出す").click()
    expect(page.get_by_role("status").filter(has_text="出しました")).to_have_text(re.compile("操作記録の CSV を出しました。$"))
