"""結合テスト IT-18（利用者と権限の管理・ログインと操作記録の照会）のうち、この周の API と画面で確かめられる分。"""
from __future__ import annotations

import csv
import re
import uuid

from playwright.sync_api import expect

from e2e_access_kit import (MESSAGES, button, close_window, confirm_dialog, field, log_count, menu_buttons, menu_link, more_field, open_screen,
                            psql, q,
                            sample_clerk, screen_message, sees, select_user, session_count, settled, shown_text,
                            ui_login, user_row, fill_login)
from evidence import Evidence


SALES_ADMIN_MENU = ["受注検索・一覧", "受注登録", "取込エラー注文一覧", "返品登録", "在庫照会", "消費報告確認",
                    "棚卸差登録", "引き上げ登録", "帳票出力", "マスタ一覧", "パスワード変更", "ヘルプ・問合せ窓口"]


def menu_names(page):
    """分類の行に並ぶ入口の名前（「準備中」の添え書きは除く）。"""
    return [re.sub(r"\s*準備中$", "", t.strip()) for t in menu_buttons(page).all_inner_texts()]


def search_logs(page, **values):
    """操作記録照会で条件を入れて探す（期間は画面の既定の今日）。"""
    search = page.get_by_role("search").first
    for name, value in values.items():
        if name == "結果":
            field(search, name).select_option(label=value)
        else:
            more_field(search, name).fill(value)
    button(search, "探す").click()


def log_rows(page):
    return page.get_by_role("table").first.locator("tbody tr")


def test_IT_18_P01(page):
    ev = Evidence("IT-18", "P1")
    user = sample_clerk()
    before = log_count("operation_type = 'ログイン' AND result = '成功' AND user_id = 'local-user-02'")
    sessions = session_count("local-user-02")
    ui_login(page, user, "internal")
    ev.step(page, 1)
    expect(menu_link(page, "受注登録")).to_be_visible()
    names = menu_names(page)
    # 「営業事務の画面だけ」は、画面一覧（screens.yaml）の営業事務の画面のうちメニューに並ぶ入口の全部との一致で見る
    ok = sorted(names) == sorted(SALES_ADMIN_MENU)
    ev.expect(page, 1, ok, "メニュー: " + "・".join(names))
    # 知らせは入口の数に数えず、出ることを別に確かめる（SC-14）
    expect(page.get_by_role("main").get_by_role("link", name=re.compile("販売許可の期限が近い"))).to_be_visible()
    added = session_count("local-user-02") - sessions
    logged = log_count("operation_type = 'ログイン' AND result = '成功' AND user_id = 'local-user-02'") - before
    ev.expect(page, 2, (added, logged) == (1, 1), f"セッション +{added} 行・ログインの操作記録 +{logged} 行")


def test_IT_18_P02(page, make_user):
    ev = Evidence("IT-18", "P2")
    user = make_user(["HOSPITAL_ORDER", "HOSPITAL_INVOICE"], name="架空 担当A1")
    ui_login(page, user)
    ev.step(page, 1)
    expect(menu_link(page, "Web 注文")).to_be_visible()
    names = menu_names(page)
    ev.expect(page, 1, {"Web 注文", "注文履歴", "請求書ダウンロード"} <= set(names), "メニュー: " + "・".join(names))


def set_office(page, code):
    """所属営業所。営業所の一覧（後の feature の API）が引けるときは選び、引けないときはコードを入れる。"""
    box = field(page, "所属営業所").last
    if box.evaluate("e => e.tagName") == "SELECT":
        box.select_option(code)
    else:
        box.fill(code)


def register_on_screen(page, login_id):
    fill_new_user(page, login_id)
    button(page, "利用者を登録").click()


def fill_new_user(page, login_id):
    field(page, "利用者区分").last.select_option(label="社員")
    field(page, "ログイン ID").last.fill(login_id)
    field(page, "社員番号").fill("Z" + uuid.uuid4().hex[:8].upper())
    field(page, "氏名").last.fill("架空 新人1")
    set_office(page, "L001")
    field(page, "メールアドレス").first.fill(login_id)
    page.get_by_role("checkbox", name="営業事務", exact=True).check()


def test_IT_18_P04(page, make_user):
    ev = Evidence("IT-18", "P4")
    admin = make_user(["IT_ADMIN"], name="架空 情シス1")
    login_id = f"shinjin01-{uuid.uuid4().hex[:6]}@example.invalid"
    ui_login(page, admin)
    where = f"user_id = {q(admin.user_id)} AND operation_type IN ('登録', '変更')"
    before = log_count(where)
    menu_link(page, "利用者・権限管理").click()
    register_on_screen(page, login_id)
    expect(page.get_by_text("利用者を登録しました").first).to_be_visible()
    close_window(page)
    select_user(page, login_id)
    button(page, "役割を割り当てる").click()
    confirm_dialog(page)
    expect(page.get_by_text(screen_message("SC-22", "MSG-05"))).to_be_visible()
    ev.step(page, 1)
    users = psql(f"SELECT user_id FROM app_user WHERE login_id = {q(login_id)}").split()
    roles = psql(f"SELECT role_code FROM user_role WHERE user_id = {q(users[0])}").split() if users else []
    added = log_count(where) - before
    ev.expect(page, 1, len(users) == 1 and roles == ["SALES_ADMIN"] and added == 2,
              f"利用者 {len(users)} 件・利用者役割 {roles}・登録と変更の操作記録 +{added} 行")


def test_IT_18_P06(page, make_user):
    ev = Evidence("IT-18", "P6")
    admin = make_user(["IT_ADMIN"])
    login_id = f"shinjin01-{uuid.uuid4().hex[:6]}@example.invalid"
    ui_login(page, admin)
    open_screen(page, "SC-22")
    posts = []
    page.on("request", lambda r: posts.append(r.url)
            if r.method == "POST" and r.url.endswith("/api/internal/users") else None)
    fill_new_user(page, login_id)
    button(page, "利用者を登録").dblclick()     # 続けて 2 回押す
    expect(page.get_by_text("利用者を登録しました").first).to_be_visible()
    page.wait_for_load_state("networkidle")
    after_double = int(psql(f"SELECT count(*) FROM app_user WHERE login_id = {q(login_id)}"))
    sent = len(posts)
    shown_after_double = page.get_by_text("がもう登録されています").count()
    assert after_double == 1, f"二度押しの後の利用者 {after_double} 件"
    close_window(page)
    # 二度押しで 2 回目の誤りの文が出ない作りなら、「新しい利用者を入れる」から同じログイン ID で入れ直して見る
    button(page, "新しい利用者を入れる").click()
    expect(field(page, "ログイン ID").last).to_have_value("")
    register_on_screen(page, login_id)
    _, actual = sees(page, re.compile("がもう登録されています"))
    ev.step(page, 1)
    count = int(psql(f"SELECT count(*) FROM app_user WHERE login_id = {q(login_id)}"))
    ok = count == 1 and "同じログイン ID か社員番号がもう登録されています" in actual
    ev.expect(page, 1, ok, f"利用者 {count} 件・二度押しで送った要求 {sent} 回・二度押しの直後の誤りの文 "
                           f"{shown_after_double} 件・入れ直して出た文「{actual}」")


def add_second_office():
    psql("INSERT INTO sales_office (office_code, office_name, office_type, created_by, created_program, "
         "updated_by, updated_program) VALUES ('E2E1', '架空第一営業所', '営業所', 'BATCH', 'E2E', 'BATCH', 'E2E') "
         "ON CONFLICT DO NOTHING")


def test_IT_18_P07(new_page, make_user):
    ev = Evidence("IT-18", "P7")
    first, second = make_user(["IT_ADMIN"]), make_user(["IT_ADMIN"])
    target = make_user(["SALES_ADMIN"], name="架空 新人1")
    add_second_office()
    a, b = ui_login(new_page(), first), ui_login(new_page(), second)
    for p in (a, b):
        open_screen(p, "SC-22")
        select_user(p, target.login_id)
    ev.step(a, 1)
    before = user_row(target.user_id).version
    set_office(a, "E2E1")
    button(a, "利用者を変更").click()
    confirm_dialog(a)
    expect(a.get_by_text("利用者を変更しました")).to_be_visible()
    field(b, "氏名").last.fill("架空 新人二")
    with b.expect_response(lambda r: r.request.method == "PUT") as caught:
        button(b, "利用者を変更").click()
    ev.step(b, 2)
    response = caught.value
    code = response.json().get("code")
    version = user_row(target.user_id).version
    # 仕様の「版 2」は読んだ版 1 の次。準備で版が変わっていても、読んだ版 + 1 で見る
    ev.expect(b, 1, response.status == 409 and code == "VERSION_CONFLICT" and version == before + 1,
              f"API {response.status} {code}・利用者の版 {version}")


def test_IT_18_P08(new_page, make_user):
    ev = Evidence("IT-18", "P8")
    admin = make_user(["IT_ADMIN"])
    target = make_user(["SALES_ADMIN"], name="架空 新人1")
    mine = ui_login(new_page(), target)
    it = ui_login(new_page(), admin)
    open_screen(it, "SC-22")
    select_user(it, target.login_id)
    button(it, "利用者を止める").click()
    confirm_dialog(it)
    expect(it.get_by_text(screen_message("SC-22", "MSG-06"))).to_be_visible()
    ev.step(it, 1)
    sessions, status = session_count(target.user_id), user_row(target.user_id).status
    ev.expect(it, 1, (sessions, status) == (0, "停止"), f"セッション {sessions} 行・利用状態 {status}")
    open_screen(mine, "SC-32")
    fill_login(mine, target.login_id, target.password)
    ev.step(mine, 2)
    ok, actual = sees(mine, screen_message("SC-11", "MSG-02"))
    ev.expect(mine, 2, ok, actual)
    # 一覧は利用状態を指定なしにして選び直す
    close_window(it)
    select_user(it, target.login_id)
    button(it, "利用者を再開").click()
    expect(it.get_by_text(screen_message("SC-22", "MSG-07"))).to_be_visible()
    ev.step(it, 3)
    ui_login(mine, target)
    status = user_row(target.user_id).status
    ev.expect(mine, 3, status == "利用中", f"利用状態 {status}・{mine.url}")


def age_sessions(user_id, seconds):
    """時計の代わりに、DB のセッションの行の時刻を過去へずらす。"""
    psql(f"UPDATE session SET started_at = started_at - interval '{seconds} seconds', "
         f"last_accessed_at = last_accessed_at - interval '{seconds} seconds', "
         f"expires_at = expires_at - interval '{seconds} seconds' WHERE user_id = {q(user_id)}")


def test_IT_18_P09(page, make_user):
    ev = Evidence("IT-18", "P9")
    user = make_user(["SALES_ADMIN"])
    ui_login(page, user)
    sessions = session_count(user.user_id)     # 画面の分と、準備でパスワードを変えた分
    age_sessions(user.user_id, 29 * 60)
    open_screen(page, "SC-16")
    ev.step(page, 1)
    # 受注検索（SC-16）の中身は後の feature。ここではログインが切れずに画面が開くことまで
    alive = settled(lambda: expect(page.get_by_role("link", name="ヘルプ・問合せ窓口").first).to_be_visible())
    # 期待 1（受注検索が開く）は受注検索が後の feature なので行を書かない。ログインが切れていないことだけ見る
    assert alive and "/login" not in page.url and session_count(user.user_id) == sessions, shown_text(page)
    age_sessions(user.user_id, 30 * 60 + 1)
    with page.expect_response(lambda r: "/api/" in r.url and r.status == 401) as caught:
        open_screen(page, "SC-16")
    ev.step(page, 2)
    code = caught.value.json().get("code")
    ok, actual = sees(page, MESSAGES["UNAUTHENTICATED"].rstrip("。").split("。")[0])
    ev.expect(page, 2, ok and code == "UNAUTHENTICATED", f"API 401 {code}・{actual}")


def test_IT_18_P10(new_api, make_user, page):
    ev = Evidence("IT-18", "P10")
    target = make_user(["SALES_ADMIN"])
    ui_login(page, sample_clerk(), "internal")
    api = new_api("internal", sample_clerk())
    version = user_row(target.user_id).version
    response = api.call("PUT", f"/api/internal/users/{target.user_id}/roles",
                        {"version": version, "role_codes": ["ACCOUNTING"]})
    ev.step(page, 1)
    roles = psql(f"SELECT role_code FROM user_role WHERE user_id = {q(target.user_id)}").split()
    body = response.text()
    ok = response.status == 403 and "FORBIDDEN" in body and "この操作をする権限がありません" in body
    ev.expect(page, 1, ok and roles == ["SALES_ADMIN"], f"API {response.status} {body[:200]}・利用者役割 {roles}")


def test_IT_18_P11(page, new_api, make_user):
    ev = Evidence("IT-18", "P11")
    admin = make_user(["IT_ADMIN"], name=f"架空 情シス{uuid.uuid4().hex[:4]}")
    api = new_api("internal", admin)
    target = make_user(["SALES_ADMIN"])
    version = user_row(target.user_id).version
    created = api.call("POST", "/api/internal/users", {
        "user_type": "社員", "login_id": f"e2e-{uuid.uuid4().hex[:8]}@example.invalid",
        "employee_no": "Z" + uuid.uuid4().hex[:8].upper(), "role_codes": ["SALES_ADMIN"],
        "employee": {"employee_name": "架空 新人1", "office_code": "L001",
                     "email": f"e2e-{uuid.uuid4().hex[:8]}@example.invalid"}})
    assigned = api.call("PUT", f"/api/internal/users/{target.user_id}/roles",
                        {"version": version, "role_codes": ["SALES_ADMIN"]})
    assert (created.status, assigned.status) == (201, 200), (created.text(), assigned.text())
    ui_login(page, admin)
    menu_link(page, "操作記録照会").click()
    search = page.get_by_role("search").first
    # 利用者は小窓で選ぶ
    search.get_by_role("button", name=re.compile("利用者|探す|選ぶ")).first.click()
    picker = page.get_by_role("dialog")
    picker.get_by_role("textbox").first.fill(admin.login_id)
    button(picker, "探す").click()
    picker.get_by_role("row").filter(has_text=admin.login_id).click()
    button(search, "探す").click()
    ev.step(page, 1)
    expect(log_rows(page).first).to_be_visible()
    # 登録・変更は操作種別の欄で数える。準備で情シス 1 が仮のパスワードを変えた 1 行は P4 の分でないので除く
    found = [[log_rows(page).nth(i).get_by_role("cell").nth(n).inner_text().strip() for n in (2, 7)]
             for i in range(log_rows(page).count())]
    setup = [r for r in found if r[1] == "パスワードの変更"]
    rows = [r for r in found if r[0] in ("登録", "変更") and r not in setup]
    response = new_api("internal", sample_clerk()).call("GET", "/api/internal/operation-logs")
    ev.step(page, 2)
    ev.expect(page, 1, sorted(r[0] for r in rows) == ["変更", "登録"],
              f"登録・変更の行 {len(rows)} 件 {rows}（ほかに準備の「パスワードの変更」{len(setup)} 行）")
    ev.expect(page, 2, response.status == 403 and "FORBIDDEN" in response.text(),
              f"API {response.status} {response.text()[:200]}")


def insert_logs(count, target_key):
    psql("INSERT INTO operation_log (operated_at, operation_type, function_id, target_key, result, created_by, "
         "created_program, updated_by, updated_program) "
         f"SELECT now(), '登録', 'FN-042', {q(target_key)}, '成功', 'BATCH', 'E2E', 'BATCH', 'E2E' "
         f"FROM generate_series(1, {int(count)})")


def test_IT_18_P12(page, make_user):
    ev = Evidence("IT-18", "P12")
    admin = make_user(["IT_ADMIN"])
    key = "E2E-" + uuid.uuid4().hex[:8]
    insert_logs(1001, key)
    ui_login(page, admin)
    open_screen(page, "SC-23")
    search_logs(page, 対象キー=key)
    ev.step(page, 1)
    ok, actual = sees(page, re.compile(r"条件に合う操作記録が\s*1,000\s*件を超えました。条件を絞ってください"))
    ev.expect(page, 1, ok, actual)


def test_IT_18_P13(page, make_user, broken):
    ev = Evidence("IT-18", "P13")
    admin = make_user(["IT_ADMIN"])
    target = make_user(["SALES_ADMIN"], name="架空 新人1")
    add_second_office()
    ui_login(page, admin)
    open_screen(page, "SC-22")
    select_user(page, target.login_id)
    version = user_row(target.user_id).version
    broken("operation_log")
    set_office(page, "E2E1")
    button(page, "利用者を変更").click()
    confirm_dialog(page)
    ev.step(page, 1)
    ok, actual = sees(page, "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください")
    office = psql("SELECT e.office_code FROM employee e JOIN app_user u ON u.employee_no = e.employee_no "
                  f"WHERE u.user_id = {q(target.user_id)}")
    after = user_row(target.user_id).version
    ev.expect(page, 1, ok and after == version and office == "L001", f"{actual}・版 {after}・所属 {office}")


def test_IT_18_P14(new_page, new_api, make_user):
    ev = Evidence("IT-18", "P14")
    admin = make_user(["IT_ADMIN"])
    e7 = make_user(["SALES_ADMIN", "ACCOUNTING"], name="架空 社員E7")
    mine = ui_login(new_page(), e7)
    it = ui_login(new_page(), admin)
    open_screen(it, "SC-22")
    select_user(it, e7.login_id)
    it.get_by_role("checkbox", name="営業事務", exact=True).uncheck()
    button(it, "役割を割り当てる").click()
    confirm_dialog(it)
    expect(it.get_by_text(screen_message("SC-22", "MSG-05"))).to_be_visible()
    ev.step(it, 1)
    removed = session_count(e7.user_id)
    with mine.expect_response(lambda r: "/api/" in r.url and r.status == 401) as caught:
        open_screen(mine, "SC-14")
    ev.step(mine, 2)
    code = caught.value.json().get("code")
    ev.expect(mine, 1, removed == 0 and code == "UNAUTHENTICATED", f"セッション {removed} 行・次の操作 401 {code}")
    ui_login(mine, e7)
    orders = "SELECT count(*) FROM order_header"
    before = psql(orders)
    response = new_api("internal", e7).call("POST", "/api/internal/orders",
                                            {"institution_code": "LOCAL001", "lines": []})
    ev.step(mine, 3)
    ok = response.status == 403 and "FORBIDDEN" in response.text() and psql(orders) == before
    ev.expect(mine, 2, ok, f"API {response.status} {response.text()[:200]}・受注 {before} → {psql(orders)} 件")


def test_IT_18_P16(new_page, new_api, make_user):
    ev = Evidence("IT-18", "P16")
    admin = make_user(["IT_ADMIN"])
    clerk = make_user(["SALES_ADMIN"])
    nobody = "user-none-" + uuid.uuid4().hex[:6]
    mine = ui_login(new_page(), clerk)
    prices = ("SELECT count(*) || ':' || coalesce(md5(string_agg(t::text, ',' ORDER BY t::text)), '') "
              "FROM contract_price t")
    unchanged_from = psql(prices)
    response = new_api("internal", clerk).call(
        "POST", "/api/internal/contract-prices/LOCAL001/P0000001/2028-04-01/approve", {"version": 1})
    ev.step(mine, 1)
    same = psql(prices) == unchanged_from
    ev.expect(mine, 1, response.status == 403 and "FORBIDDEN" in response.text() and same,
              f"API {response.status} {response.text()[:200]}・契約単価の表（{unchanged_from.split(':')[0]} 行）"
              f"{'は変わらない' if same else 'が変わった'}")
    other = new_page()
    fill_login(other, nobody, "999999")
    expect(other.get_by_text(screen_message("SC-11", "MSG-01"))).to_be_visible()
    ev.step(other, 2)
    it = ui_login(new_page(), admin)
    open_screen(it, "SC-23")
    search_logs(it, 結果="拒否")
    ev.step(it, 3)
    expect(log_rows(it).first).to_be_visible()
    texts = log_rows(it).all_inner_texts()
    # 一覧の利用者は氏名とログイン ID で出る
    of_clerk = [t for t in texts if clerk.login_id in t]
    # 入力ログイン ID は、行を選んだときの見るだけの欄に出る
    empty_user, of_nobody = [], []
    for i in range(log_rows(it).count()):
        line = log_rows(it).nth(i)
        user = line.get_by_role("cell").nth(1).inner_text().strip()
        if user:
            continue
        line.click()
        view = it.get_by_role("region", name="操作記録")
        expect(view).to_be_visible()
        if nobody in view.inner_text():
            of_nobody.append(i)
            empty_user.append(user)
        it.keyboard.press("Escape")
        expect(view).to_have_count(0)
    ev.expect(it, 2, len(of_clerk) == 1 and len(of_nobody) == 1 and empty_user == [""],
              f"営業事務の拒否 {len(of_clerk)} 件・{nobody} の失敗 {len(of_nobody)} 件（利用者の欄 {empty_user}）")


def test_IT_18_P17(page, make_user, broken):
    ev = Evidence("IT-18", "P17")
    admin = make_user(["IT_ADMIN"])
    e5 = make_user(["SALES_ADMIN"], name="架空 社員E5")
    ui_login(page, admin)
    where = f"user_id = {q(admin.user_id)} AND operation_type = '参照'"
    before = log_count(where)
    with page.expect_response(lambda r: r.url.split("?")[0].endswith("/api/internal/users")):
        open_screen(page, "SC-22")
    opened = log_count(where)
    select_user(page, e5.login_id)
    ev.step(page, 1)
    # 画面を開いたときの検索（opened まで）は数えず、探す（API-086）と照会（API-087）の 2 件を数える
    added = log_count(where) - opened
    ev.expect(page, 1, added == 2, f"中身が出た・参照の操作記録 +{added} 件（画面を開いた分 {opened - before} 件は別）")
    open_screen(page, "SC-22")
    search = page.get_by_role("search").first
    field(search, "氏名").fill(e5.login_id)
    button(search, "探す").click()
    row = page.get_by_role("row").filter(has_text=e5.login_id)
    expect(row).to_be_visible()
    broken("operation_log")
    with page.expect_response(lambda r: r.url.endswith(e5.user_id)) as caught:
        row.click()
    ev.step(page, 2)
    code = caught.value.json().get("code")
    shown = field(page, "ログイン ID").last.input_value()
    ev.expect(page, 2, code == "OPERATION_LOG_FAILED" and shown != e5.login_id,
              f"API {caught.value.status} {code}・利用者の区画のログイン ID「{shown}」")


def test_IT_18_P21(page, make_user):
    ev = Evidence("IT-18", "P21")
    admin = make_user(["IT_ADMIN"])
    for value in ("=1+1", "@cmd"):
        fill_login(page, value, "999999")
        expect(page.get_by_text(screen_message("SC-11", "MSG-01"))).to_be_visible()
    ui_login(page, admin)
    open_screen(page, "SC-23")
    with page.expect_download() as caught:
        button(page, "操作記録の CSV を出す").click()
    ev.step(page, 1)
    with open(caught.value.path(), encoding="utf-8-sig", newline="") as f:
        header, *rows = list(csv.reader(f))
    cells = [c for row in rows for c in row]
    dates = [row[header.index("操作日時")] for row in rows]
    counted = [c for row in rows for c in row if re.search(r"\d+ 件", c)]
    plain = bool(dates) and not any(c.startswith("'") for c in dates + counted)
    bad = [c for c in cells if c.startswith(("=", "@"))]
    ok = "'=1+1" in cells and "'@cmd" in cells and not bad and plain
    ev.expect(page, 1, ok, f"'=1+1 {'あり' if "'=1+1" in cells else 'なし'}・'@cmd "
                           f"{'あり' if "'@cmd" in cells else 'なし'}・式の形の欄 {bad[:3]}・操作日時 {len(dates)} 欄と"
                           f"件数を含む欄 {len(counted)} 欄の頭の引用符 {'なし' if plain else 'あり'}"
                           "（件数だけの列は CSV に無い）")


def test_IT_18_P22(new_page, new_api, make_user):
    ev = Evidence("IT-18", "P22")
    admin = make_user(["IT_ADMIN"])
    e9 = make_user(["SALES_ADMIN"], name="架空 社員E9")
    mine = ui_login(new_page(), e9)
    it = ui_login(new_page(), admin)
    open_screen(it, "SC-22")
    select_user(it, e9.login_id)
    today = psql("SELECT current_date")
    field(it, "在籍状態").select_option(label="退職")
    field(it, "退職日").fill(today)
    button(it, "利用者を変更").click()
    confirm_dialog(it)
    expect(it.get_by_text("利用者を変更しました")).to_be_visible()
    ev.step(it, 1)
    sessions, status = session_count(e9.user_id), user_row(e9.user_id).status
    with mine.expect_response(lambda r: "/api/" in r.url and r.status == 401) as caught:
        open_screen(mine, "SC-14")
    code = caught.value.json().get("code")
    login = new_api("internal").call("POST", "/api/auth/local/login",
                                     {"login_id": e9.login_id, "password": e9.password})
    ev.step(mine, 2)
    ok = (sessions, status, code) == (0, "停止", "UNAUTHENTICATED") and "ACCOUNT_SUSPENDED" in login.text()
    ev.expect(mine, 1, ok, f"利用状態 {status}・セッション {sessions} 行・次の操作 {code}・ログイン {login.text()[:120]}")
    version = user_row(e9.user_id).version
    response = new_api("internal", admin).call("POST", f"/api/internal/users/{e9.user_id}/resume",
                                               {"version": version})
    ev.step(it, 3)
    status = user_row(e9.user_id).status
    ev.expect(it, 2, "VALIDATION_ERROR" in response.text() and status == "停止",
              f"API {response.status} {response.text()[:120]}・利用状態 {status}")
