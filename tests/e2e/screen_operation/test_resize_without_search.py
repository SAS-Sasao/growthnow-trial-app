"""「窓の大きさを変えても、読んである行だけで出し直し、操作記録を探し直さない」（PA-02。DC-251）。"""
from __future__ import annotations

import re
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, then, when

from e2e_screen_operation_kit import button, press, search_area
from test_tab_input_kept import bind, enter

TOTAL = 39
LOG = {"operated_at": "2027-01-01T01:00:00Z", "user_id": "U1", "display_name": "架空", "login_id": "a@example.invalid", "operation_type": "変更",
       "function_id": "FN-042", "target_table": "app_user", "client_address": "192.0.2.1", "result": "成功", "operation_detail": "架空"}


@bind("窓の大きさを変えても、読んである行だけで出し直し、操作記録を探し直さない")
def test_探し直さない():
    pass


def answer(request):
    """page と size のとおりに、39 件のうちの行を返す。"""
    query = parse_qs(urlsplit(request.url).query)
    page, size = int(query["page"][0]), int(query["size"][0])
    numbers = range((page - 1) * size + 1, min(page * size, TOTAL) + 1)
    return 200, {"items": [{**LOG, "log_no": n, "target_key": f"K{n:03}"} for n in numbers], "total": TOTAL, "page": page, "size": size}


def open_logs(sign_in):
    page, server = enter(sign_in, "情報システム部", "/operation-logs",
                         lambda server: server.on("GET", r"/api/internal/operation-logs\?", answer))
    expect(body(page).first).to_be_visible()
    return page, server


def toggle_more(page):
    search_area(page).get_by_role("button", name=re.compile("^ほかの条件")).click()


def body(page):
    return page.get_by_role("region", name="一覧", exact=True).locator("tbody tr")


def keys(page):
    """出ている行の対象キー。"""
    return [re.search(r"K\d{3}", text)[0] for text in body(page).all_inner_texts()]


def resize(page, height):
    before = body(page).count()
    page.set_viewport_size({"width": 1366, "height": height})
    expect(body(page)).not_to_have_count(before)


@given("情報システム部が操作記録照会で、1 件を選んで中身を見ている", target_fixture="seen")
def _viewing(sign_in):
    page, server = open_logs(sign_in)
    body(page).nth(2).click()
    expect(page.get_by_role("main")).to_contain_text("192.0.2.1")
    return {"page": page, "server": server, "count": body(page).count(), "height": page.viewport_size["height"], "calls": len(server.calls)}


@when("情報システム部が窓の高さを縮めて元に戻す")
def _resize(seen):
    page = seen["page"]
    resize(page, 560)
    seen["small"] = body(page).count()
    resize(page, seen["height"])


@then("一覧の件数は高さに合わせて変わり、元の件数に戻る")
def _counts(seen):
    assert seen["small"] < seen["count"]
    expect(body(seen["page"])).to_have_count(seen["count"])
    assert keys(seen["page"]) == [f"K{n:03}" for n in range(1, seen["count"] + 1)]


@then("見ている中身は開いたまま残る")
def _still_open(seen):
    expect(seen["page"].get_by_role("main")).to_contain_text("192.0.2.1")


@then("中身を閉じてほかの条件を開いて閉じるまで、探し直しは一度も起きない")
def _no_search(seen):
    page = seen["page"]
    press(page, "Esc")
    for _ in range(2):
        before = body(page).count()
        toggle_more(page)
        expect(body(page)).not_to_have_count(before)
    expect(body(page)).to_have_count(seen["count"])
    assert len(seen["server"].calls) == seen["calls"]


@pytest.mark.e2e
def test_開いたときの読み込みは_1回だけ(sign_in):
    _, server = open_logs(sign_in)
    assert len(server.calls) == 1


@pytest.mark.e2e
def test_足りない行があるときと_探したときは_読む(sign_in):
    page, server = open_logs(sign_in)
    count = body(page).count()
    resize(page, 900)
    expect(body(page)).not_to_have_count(count)
    grown = body(page).count()
    assert grown > count and keys(page) == [f"K{n:03}" for n in range(1, grown + 1)]
    calls = len(server.calls)
    assert calls == 2
    button(page, "次へ").click()
    expect(body(page).first).to_contain_text(f"K{grown + 1:03}")
    button(search_area(page), "探す").last.click()
    expect(body(page).first).to_contain_text("K001")
    assert len(server.calls) == calls + 2
