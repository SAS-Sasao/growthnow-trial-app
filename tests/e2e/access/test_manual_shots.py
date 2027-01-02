"""操作マニュアル（DOC-O03）の写しを、説明書向けのデータで撮る。置き場所は tests/e2e/access/（共通の部品を使うため）。

    uv run pytest tests/e2e/access/test_manual_shots.py

撮った物は out/manual-shots/<日時>/ に残る。テストの成績（out/evidence）には数えない。撮った後に uv run python tools/manual_shots.py keep を打つと、
説明書に載せる分が docs/03-operations/manual-shots/ に写る。見本の営業所と社員の名前は、撮る間だけ置き換え、終わりに戻す（ほかの画面の試験と同じ DB を使うため）。
説明書の手順（docs/03-operations/user-manual.yaml）の shot と mark は、ここで付ける番号と印の名前を指す。
データは実在しない名前で、画面に出てもよい形にする（試験の印の字を使わない。道具が知らせる）。
"""
from __future__ import annotations

import datetime as dt
import os
import pathlib
import re
import subprocess
import sys

import pytest
from playwright.sync_api import expect

from e2e_access_kit import (ROOT, URLS, button, field, mailed_password, menu_link, open_screen, psql, q, route, sample_admin,
                       ui_login)

TOOLS = pathlib.Path(os.environ.get("EVIDENCE_TOOLS", ROOT / "tools"))
sys.path.insert(0, str(TOOLS))
import evidence_capture as EC  # noqa: E402

sys.path.remove(str(TOOLS))

PASSWORD = "kaede-hibari-31"          # この撮影だけで使う値（手元の架空の値）
ADMIN = ("佐藤 陽子", "sato.yoko@example.co.jp", "E1001", "IT_ADMIN")
TARGET = ("中村 直樹", "nakamura.naoki@example.co.jp", "E1002", "SALES_ADMIN")
OFFICE = "東京第一営業所"
SEED_PEOPLE = {"LOCAL-E01": ("鈴木 一郎", "suzuki.ichiro@example.co.jp"), "LOCAL-E02": ("高橋 美咲", "takahashi.misaki@example.co.jp"),
               "LOCAL-E03": ("田中 健", "tanaka.ken@example.co.jp")}
# 部品の見本の入口は開発のサーバだけに出る（本番の組み立てでは消える）。本番と同じ画面になるように隠す
HIDE_DEV = """document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('style');
s.textContent = 'a[href="/catalog"]{display:none !important}'; document.head.appendChild(s); });"""


@pytest.fixture(scope="module")
def recorder():
    started = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="seconds")
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    where = ROOT / "out/manual-shots" / started.replace(":", "").replace("+0900", "")
    tag = subprocess.run(["git", "tag", "-l", "spec/v*", "--sort=-v:refname"], cwd=ROOT, capture_output=True, text=True).stdout.split()[0]
    return EC.Recorder(ROOT, where, {"spec_tag": tag, "commit": commit, "executor": "説明書向けの撮影", "started": started})


@pytest.fixture
def people(new_api):
    """説明書向けの利用者を作り、見本の名前を置き換える。作り直しても同じ形になる。"""

    def make(name, address, number, role):
        if not psql(f"SELECT user_id FROM app_user WHERE login_id = {q(address)}"):
            body = {"login_id": address, "role_codes": [role], "user_type": "社員", "employee_no": number,
                    "employee": {"employee_name": name, "office_code": "L001", "email": address}}
            made = new_api("internal", sample_admin()).call("POST", "/api/internal/users", body)
            assert made.status == 201, (made.status, made.text())
            first = type("U", (), {"login_id": address, "password": mailed_password(address)})
            api = new_api("internal", first)
            changed = api.call("POST", "/api/auth/password", {"current_password": first.password, "new_password": PASSWORD})
            assert changed.status == 204, (changed.status, changed.text())
            api.call("POST", "/api/internal/auth/logout", {"reason": "操作"})
        return type("U", (), {"login_id": address, "password": PASSWORD, "name": name, "side": "internal"})

    admin, target = make(*ADMIN), make(*TARGET)
    office = psql("SELECT office_name FROM sales_office WHERE office_code = 'L001'")
    staff = {number: psql(f"SELECT employee_name FROM employee WHERE employee_no = {q(number)}") for number in SEED_PEOPLE}
    mails = {number: psql(f"SELECT email FROM employee WHERE employee_no = {q(number)}") for number in SEED_PEOPLE}
    psql(f"UPDATE sales_office SET office_name = {q(OFFICE)} WHERE office_code = 'L001'")
    for number, (name, address) in SEED_PEOPLE.items():
        psql(f"UPDATE employee SET employee_name = {q(name)}, email = {q(address)} WHERE employee_no = {q(number)}")
    yield admin, target
    psql(f"UPDATE sales_office SET office_name = {q(office)} WHERE office_code = 'L001'")
    for number in SEED_PEOPLE:
        psql(f"UPDATE employee SET employee_name = {q(staff[number])}, email = {q(mails[number])} WHERE employee_no = {q(number)}")


def test_manual_password_reset(new_page, recorder):
    """UM-01 パスワードを忘れたときに再設定する（SC-31）。"""
    page = new_page()
    page.context.add_init_script(HIDE_DEV)
    page.goto(URLS["portal"] + route("SC-31"))
    login, send = field(page, "ログイン ID"), button(page, "再設定を申し込む")
    expect(send).to_be_visible()
    with recorder.step("UM-01", "P1", 1, page=page, log=False, screen="SC-31", mark={"ログインID": login, "申込": send}):
        login.fill("yamada.hanako@example.co.jp")
        send.click()
        expect(page.get_by_text("再設定の案内").first).to_be_visible()


def test_manual_user_change(new_page, recorder, people):
    """UM-02 利用者の情報と役割を変える（SC-14・SC-22）。"""
    admin, target = people
    page = new_page()
    page.context.add_init_script(HIDE_DEV)
    ui_login(page, admin)
    entry = menu_link(page, "利用者・権限管理")
    with recorder.step("UM-02", "P1", 1, page=page, log=False, screen="SC-14", mark={"利用者・権限管理": entry}):
        entry.click()
        expect(page.get_by_role("search").first).to_be_visible()
    search = page.get_by_role("search").first
    field(search, "氏名").fill(target.login_id)
    field(search, "利用状態").select_option("")
    button(search, "探す").click()
    row = page.get_by_role("row").filter(has_text=target.login_id)
    row.click()
    expect(field(page, "ログイン ID").last).to_have_value(target.login_id)
    marks = {"氏名の欄": field(search, "氏名"), "探す": button(search, "探す"), "行": row,
             "ログインID": field(page, "ログイン ID").last, "在籍状態": field(page, "在籍状態"), "氏名": field(page, "氏名").last,
             "所属営業所": field(page, "所属営業所").last, "変更": button(page, "利用者を変更"),
             "役割": page.get_by_role("group", name=re.compile("^役割の選択")).locator(":scope > div").first,   # 見出しを除いた、チェックの並び
             "割り当て": button(page, "役割を割り当てる")}
    with recorder.step("UM-02", "P1", 2, page=page, log=False, screen="SC-22", mark=marks):
        pass
