"""一覧の読み込みの失敗が続く間に窓の大きさを変えても、同じ失敗の窓は 1 回だけ出す。人が探したときは、その都度知らせる。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import button, search_area, window, windows
from test_resize_without_search import answer, body, open_logs
from test_tab_input_kept import BROKEN

LOGS = r"/api/internal/operation-logs\?"


def resize(page, server, height):
    """高さを変え、件数を数え直した読み込みが 1 回終わるまで待つ。"""
    before = len(server.calls)
    page.set_viewport_size({"width": 1366, "height": height})
    for _ in range(50):
        if len(server.calls) > before:
            break
        page.wait_for_timeout(100)
    assert len(server.calls) > before, "読み直しが起きていない"
    page.wait_for_timeout(300)


def close(page):
    expect(window(page, "エラー")).to_be_visible()
    button(windows(page), "閉じる").click()
    expect(windows(page)).to_have_count(0)


@pytest.mark.e2e
def test_窓の大きさを変えるたびには_出さない(sign_in):
    page, server = open_logs(sign_in)
    count = body(page).count()
    server.on("GET", LOGS, BROKEN)
    resize(page, server, 800)
    close(page)
    for height in (900, 1000):
        resize(page, server, height)
        expect(windows(page)).to_have_count(0)
    assert body(page).count() == count                       # 出ていた行は残る（DC-254）


@pytest.mark.e2e
def test_探して失敗した後も_大きさを変えただけでは出さない_探せばまた出す(sign_in):
    page, server = open_logs(sign_in)
    server.on("GET", LOGS, BROKEN)
    for _ in range(2):
        button(search_area(page), "探す").last.click()
        close(page)
    resize(page, server, 800)
    expect(windows(page)).to_have_count(0)


@pytest.mark.e2e
def test_一度読めた後の新しい失敗は_また知らせる(sign_in):
    page, server = open_logs(sign_in)
    server.on("GET", LOGS, BROKEN)
    resize(page, server, 750)
    close(page)
    server.on("GET", LOGS, answer)
    resize(page, server, 850)
    server.on("GET", LOGS, BROKEN)
    resize(page, server, 1000)
    close(page)
