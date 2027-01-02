"""待っている間に、画面を離れたとき・出力を中止したとき。

- 保存の途中で画面を離れても、保存できたことは移った先の窓で知らせる（知らせないと、もう一度押して二重になる）。
  読み直せなかったときの「読み直す」の文は出さない（そのボタンは、移った先には無い）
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


def left_while(sign_in, who, screen, method, operate):
    """一覧から画面へ移り、操作して、method の返事を待つ間にブラウザの「戻る」で一覧へ戻ったところ。"""
    case = SCREENS[screen][0]()
    page = sign_in(LOGINS[who], "SC-14")
    server = Server(page)
    page.clock.install()
    case.install(server)
    page.goto(URLS["internal"] + "/sc-21")
    page.wait_for_load_state("networkidle")
    page.evaluate("p => { history.pushState({}, '', p); dispatchEvent(new PopStateEvent('popstate', { state: {} })); }", case.path)
    operate(page, server, case)
    expect(bottom_bar(page).get_by_text("処理しています")).to_be_visible()
    for _ in range(50):
        if server.held:
            break
        page.wait_for_timeout(100)
    assert server.held, f"{method} の返事を待つ所まで進んでいない"
    page.go_back()
    expect(page).to_have_url(re.compile("/sc-21$"))
    expect(windows(page)).to_have_count(0)
    return page, server


def told_done(page, text):
    """完了の窓が 1 つだけ出て、移った先に無い「読み直す」は勧めない。"""
    expect(window(page, "完了")).to_contain_text(text)
    expect(windows(page)).to_have_count(1)
    expect(windows(page)).not_to_contain_text("読み直")
    button(windows(page), "閉じる").click()
    expect(windows(page)).to_have_count(0)


@pytest.mark.e2e
@pytest.mark.parametrize("method,reply", [("PUT", "届く"), ("GET", "届く"), ("GET", "失敗する"), ("GET", "来ない")])
def test_保存の途中で画面を離れても_保存できたことを移った先で知らせる(sign_in, method, reply):
    def save(page, server, case):
        case.box(page, "").fill("直した住所")
        server.hold = {method}
        press(page, "F9")

    page, server = left_while(sign_in, "経理", "請求先マスタ登録", method, save)
    if reply == "失敗する":
        server.held = [(route, 500, {"code": "INTERNAL_ERROR"}) for route, _, _ in server.held]
    if reply == "来ない":
        page.clock.run_for(31_000)
    else:
        server.release(method)
    told_done(page, "請求先を変更しました")
    assert len(server.sent("PUT")) == 1


@pytest.mark.e2e
@pytest.mark.parametrize("reread", ["届く", "失敗する"])
def test_仮のパスワードの発行の途中で離れても_発行できたことを移った先で知らせる(sign_in, reread):
    """一覧に跡が出ないので、知らせないともう一度発行し、先に届いた物が使えなくなる。"""
    def issue(page, server, case):
        server.on("POST", r"/api/internal/users/U0000009/", (200, {}))
        case.ready(page)
        server.hold = {"POST"}
        button(page, "仮のパスワードを発行").first.click()
        button(windows(page), re.compile("^はい")).click()

    page, server = left_while(sign_in, "情報システム部", "利用者・権限管理", "POST", issue)
    if reread == "失敗する":
        server.on("GET", r"/api/internal/users", (500, {"code": "INTERNAL_ERROR"}))
    server.release("POST")
    told_done(page, "仮のパスワードを発行して本人へメールで送りました")
    assert len(server.sent("POST")) == 1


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
