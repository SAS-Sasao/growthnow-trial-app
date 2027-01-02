"""待っている間に、画面を離れたとき・出力を中止したとき。

- 保存の後の読み直しを待つ間に画面を離れたら、移った先で窓を出さない（「読み直す」のボタンは、移った先には無い）
- CSV を受け取る途中で「出力を中止」を押したら、ファイルを保存しない
- CSV は作るのに時間がかかるので、待つ上限（30 秒）で切らない。やめるときは「出力を中止」を押す
"""
from __future__ import annotations

import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import LOGINS, URLS, bottom_bar, button, press, window, windows
from test_resize_without_search import open_logs
from test_tab_input_kept import Server
from test_working_fields import SCREENS

CSV = r"/api/internal/operation-logs\?.*format=csv"
EXPORT = "操作記録の CSV を出す"


@pytest.fixture
def slow_csv():
    """頭と 1 行目を返した後、finish() まで続きを返さない口。"""
    go_on = threading.Event()

    class Slow(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/csv")
            self.end_headers()
            try:
                self.wfile.write(b"a,b\r\n")
                self.wfile.flush()
                go_on.wait(20)
                self.wfile.write(b"1,2\r\n")
            except OSError:
                pass                                            # 画面の側が切った

    place = ThreadingHTTPServer(("127.0.0.1", 0), Slow)
    threading.Thread(target=place.serve_forever, daemon=True).start()
    place.finish = go_on.set
    yield place
    go_on.set()
    place.shutdown()
    place.server_close()


def exporting(sign_in, slow_csv):
    page, _ = open_logs(sign_in)
    saved = []
    page.on("download", lambda d: saved.append(d.suggested_filename))
    page.route(re.compile(CSV), lambda route: route.continue_(url=f"http://127.0.0.1:{slow_csv.server_port}/csv"))
    with page.expect_response(re.compile(CSV + "|/csv$")):
        button(page, EXPORT).click()
    page.wait_for_timeout(300)
    return page, saved


@pytest.mark.e2e
def test_受け取る途中で中止したら_ファイルを保存しない(sign_in, slow_csv):
    page, saved = exporting(sign_in, slow_csv)
    button(page, "出力を中止").click()
    expect(page.get_by_text("出力を中止しました。")).to_be_visible(timeout=2_000)
    slow_csv.finish()
    page.wait_for_timeout(1_000)
    assert saved == []


@pytest.mark.e2e
def test_中止しなければ_最後まで受け取って保存する(sign_in, slow_csv):
    page, saved = exporting(sign_in, slow_csv)
    slow_csv.finish()
    expect(page.get_by_text("出力を中止しました。")).to_have_count(0)
    expect(button(page, "出力を中止")).to_have_count(0)
    page.wait_for_timeout(300)
    assert len(saved) == 1


@pytest.mark.e2e
def test_CSV_は_30_秒を過ぎても待つ(sign_in):
    page, server = open_logs(sign_in)
    page.clock.install()
    server.on("GET", CSV, (200, {}))
    server.hold = {"GET"}
    button(page, EXPORT).click()
    expect(button(page, "出力を中止")).to_be_visible()
    page.wait_for_timeout(300)
    page.clock.run_for(60_000)
    expect(button(page, "出力を中止")).to_be_visible()
    with page.expect_download():
        server.release("GET")


@pytest.mark.e2e
@pytest.mark.parametrize("reply", ["来ない", "失敗する", "届く"])
def test_読み直しを待つ間に画面を離れたら_移った先で窓を出さない(sign_in, reply):
    case = SCREENS["請求先マスタ登録"][0]()
    page = sign_in(LOGINS["経理"], "SC-14")
    server = Server(page)
    page.clock.install()
    case.install(server)
    page.goto(URLS["internal"] + "/sc-21")
    page.wait_for_load_state("networkidle")
    page.evaluate("p => { history.pushState({}, '', p); dispatchEvent(new PopStateEvent('popstate', { state: {} })); }", case.path)
    box = case.box(page, "")
    box.fill("直した住所")
    server.hold = {"GET"}
    press(page, "F9")
    expect(bottom_bar(page).get_by_text("処理しています")).to_be_visible()
    for _ in range(50):
        if server.held:
            break
        page.wait_for_timeout(100)
    assert len(server.sent("PUT")) == 1 and server.held, "読み直しを待つ所まで進んでいない"
    page.go_back()
    expect(page).to_have_url(re.compile("/sc-21$"))
    if reply == "失敗する":
        server.held = [(route, 500, {"code": "INTERNAL_ERROR"}) for route, _, _ in server.held]
    if reply != "来ない":
        server.release("GET")
    page.clock.run_for(31_000)
    page.wait_for_timeout(500)
    expect(windows(page)).to_have_count(0)


@pytest.mark.e2e
def test_パスワードの再設定の返事が来なければ_済んだか分からないと知らせる(new_page):
    page = new_page()
    page.clock.install()
    page.route(re.compile("/password-reset/confirm$"), lambda route: None)
    page.goto(URLS["internal"] + "/password-reset?token=t")
    for at in (0, 1):
        page.get_by_role("main").locator("input").nth(at).fill("kakuu-no-aikotoba-9")
    button(page, "パスワードを設定").click()
    page.wait_for_timeout(300)
    page.clock.run_for(31_000)
    expect(window(page, "エラー")).to_contain_text("済んだか分かりません")
    expect(window(page, "エラー")).to_contain_text("新しいパスワードでログインできるか")
