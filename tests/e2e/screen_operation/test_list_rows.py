"""1 ページの件数は、枠線を含む一覧の区画の高さから数える（PA-02）。"""
from __future__ import annotations

import json
from urllib.parse import parse_qs, urlparse

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import CLERK, not_scrollable

ROWS = [{"institution_code": f"K{no:03}", "institution_name": f"架空の病院 {no}", "institution_type": "病院", "office_code": "L001",
         "closing_day_type": "月末", "trade_status": "取引中"} for no in range(1, 61)]


def many(call):
    asked = parse_qs(urlparse(call.request.url).query)
    page, size = int(asked.get("page", ["1"])[0]), int(asked.get("size", ["50"])[0])
    call.fulfill(status=200, content_type="application/json", body=json.dumps(
        {"items": ROWS[(page - 1) * size:page * size], "page": page, "size": size, "total": len(ROWS)}))


@pytest.mark.e2e
@pytest.mark.parametrize("width,height,count", [(1366, 633, 12), (1278, 956, 23)])
def test_SC21_区画に入る件数を出す(sign_in, width, height, count):
    page = sign_in(CLERK, "SC-14", viewport={"width": width, "height": height})
    page.route("**/api/internal/institutions?*", many)
    page.goto(page.url.replace("/menu", "/sc-21"))
    rows = page.get_by_role("region", name="一覧", exact=True).locator("tbody tr")
    expect(rows).to_have_count(count)
    expect(rows.last).to_be_in_viewport(ratio=0.99)
    # 表の中も、縦に送らずに最後の行まで見える
    assert page.locator("main table").first.evaluate("e => e.parentElement.scrollHeight - e.parentElement.clientHeight") <= 0
    not_scrollable(page)
