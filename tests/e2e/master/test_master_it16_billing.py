"""結合テスト IT-16 の P15・P16・P25（販売許可期限通知 BT-10）と P18〜P24・P26〜P28。

P17（送れないときの送り直し）は連携送信が後の feature なので結び付けない。
BT-10 は時計を渡すため api のコンテナで jobs.run を呼ぶ。宛先の一覧の中身は、送信待ちの本文ではなく
ジョブと同じ一覧の取り出し（list_expiring）で確かめる。DB は共有なので、今回の利用者と医療機関の分だけを数える。
"""
from __future__ import annotations

import datetime as dt

from playwright.sync_api import expect

from master_e2e import (BUSY, Case, browser, button, check, choose, close_window, code, field, fill, held, in_api, login, make_user,
                        message, more_field, new_api, new_page, open_path, open_tab, panel, paper, playwright, press,
                        pressed, problem, psql, q, row, scalar, setup, writes, exclusive)
from test_master_it16_institution import INSTITUTIONS, add_license, count, fill_institution, open_institution

_KEYS = ("version", "institution_name", "institution_name_kana", "institution_type", "billing_code", "office_code",
         "sales_rep_no", "closing_day_type", "trade_status", "phone_no", "postal_code", "address",
         "invoice_mail_required", "lot_on_invoice", "consignment_enabled", "web_order_enabled", "edi_enabled",
         "edi_partner_code", "trade_stopped_on")

RUN_NOTICE = """
import datetime as dt, os, sys
from growthnow_trial import jobs
from growthnow_trial.adapter.bootstrap import AdapterSettings
day = dt.date.fromisoformat(sys.argv[1])
now = dt.datetime.combine(day, dt.time(7), dt.timezone(dt.timedelta(hours=9)))
raise SystemExit(jobs.run('BT-10', AdapterSettings.from_env(os.environ), clock=lambda: now))
"""

LIST_EXPIRING = """
import datetime as dt, os, sys
from growthnow_trial.adapter.bootstrap import AdapterSettings, master_org
from growthnow_trial.adapter.bootstrap.shared import Shared
from growthnow_trial.application.common import system_clock
s = AdapterSettings.from_env(os.environ)
cases = master_org.compose(Shared(s.engine(), system_clock))
for item in cases.check_sales_license.list_expiring(dt.date(2028, 2, 21), sys.argv[1]):
    print(item['institution_code'] if isinstance(item, dict) else item.institution_code)
"""


def keiri(setup, key="経理1"):
    return setup.who(key, "ACCOUNTING", "経理 " + key[-1])


def jimu(setup, key="営業事務1"):
    return setup.who(key, "SALES_ADMIN", "営業事務 " + key[-1])


def body_of(setup, institution, **changes):
    """API-041 の本文を今の値から作る。"""
    now = setup.api("営業事務1").call("GET", f"{INSTITUTIONS}/{institution}").json()
    return {key: now[key] for key in _KEYS if now.get(key) is not None} | changes


def put_institution(setup, who, institution, body):
    return setup.api(who).call("PUT", f"{INSTITUTIONS}/{institution}", body)


def institution_row(columns, institution):
    return row(f"SELECT {columns} FROM medical_institution WHERE institution_code = {q(institution)}")


def queued(people):
    return [scalar("SELECT count(*) FROM outbound_queue WHERE channel = 'メール' "
                   f"AND source_key LIKE '販売許可期限:%' || {q(who.user_id)}") for who in people]


def run_notice(day):
    with exclusive("bt10"):
        rc, output = in_api("python", "-c", RUN_NOTICE, day)
    assert rc == 0, output
    return output


def expiring(rep):
    rc, output = in_api("python", "-c", LIST_EXPIRING, rep.employee_no)
    assert rc == 0, output
    return set(output.split())


def job_detail():
    return psql("SELECT * FROM job_log WHERE job_id = 'BT-10' ORDER BY job_run_id DESC LIMIT 1")


def test_IT_16_P15_P16_P25(setup, new_page):
    clerks = [jimu(setup), jimu(setup, "営業事務2")]
    rep = setup.who("営業1", "SALES", "営業 1")
    m1, m2, m3 = (setup.institution(name=f"テスト病院 M{n}", sales_rep_no=rep.employee_no) for n in (1, 2, 3))
    add_license(setup, m1, valid_to="2028-04-21", valid_from="2027-04-01")
    add_license(setup, m2, valid_to="2028-04-22", valid_from="2027-04-01")
    add_license(setup, m3, valid_to="2028-03-31", valid_from="2027-04-01")
    add_license(setup, m3, valid_to="2034-03-31", valid_from="2028-04-01")
    people = [*clerks, rep]
    with Case("IT-16", "P15") as case:
        run_notice("2028-02-21")
        listed = expiring(rep)
        page = paper(new_page(), "販売許可期限通知（BT-10・2028-02-21 7 時）",
                     f"ジョブ記録: {job_detail()}\n送信待ち（営業事務 1・2・営業 1）: {queued(people)}\n"
                     f"営業 1 宛ての一覧の医療機関: {sorted(listed)}\n今回の M1={m1} M2={m2} M3={m3}")
        case.step(page, 1)
        case.expect(page, 1, queued(people) == [1, 1, 1] and listed == {m1},
                    f"送信待ち {queued(people)}・一覧 {sorted(listed)}（M1={m1}）")
    with Case("IT-16", "P25") as case:
        case.step(page, 1)
        case.expect(page, 1, m1 in listed and m3 not in listed,
                    f"一覧に M1 {m1 in listed}・M3 {m3 in listed}")
    with Case("IT-16", "P16") as case:
        run_notice("2028-02-22")
        page = paper(new_page(), "販売許可期限通知（BT-10・2028-02-22 の 2 回目）",
                     f"ジョブ記録: {job_detail()}\n送信待ち（営業事務 1・2・営業 1）: {queued(people)}")
        case.step(page, 1)
        case.expect(page, 1, queued(people) == [1, 1, 1], f"送信待ち {queued(people)}")


def corporate(setup, names=("テスト病院 K1", "テスト病院 K2")):
    """法人一括（締め日区分 月末）の請求先と、属する医療機関。"""
    billing = setup.billing(billing_type="法人一括", closing="月末", name="テスト法人 K")
    return billing, [setup.institution(billing, name=name) for name in names]


def closings(billing):
    return psql("SELECT closing_day_type || ' 版' || version FROM medical_institution "
                f"WHERE billing_code = {q(billing)} ORDER BY institution_code").split("\n")


def test_IT_16_P18(setup, new_page):
    billing, _ = corporate(setup, ("テスト病院 K1",))
    second = code("H")
    with Case("IT-16", "P18") as case:
        status, error, text, whole = problem(setup.jimu().call("POST", INSTITUTIONS, {
            "institution_code": second, "institution_name": "テスト病院 K2", "institution_name_kana": "テストビョウイン",
            "institution_type": "病院", "billing_code": billing, "office_code": "S01", "closing_day_type": "20日",
            "trade_status": "取引中"}))
        page = paper(new_page(), "締め日区分の違う医療機関の登録の API の応答", whole)
        case.step(page, 1)
        case.expect(page, 1, error == "CLOSING_GROUP_MISMATCH"
                    and text.startswith("同じ請求先の医療機関と締め日区分が違います"), f"{status} {error}「{text}」")
        total = count("medical_institution", "institution_code", second)
        case.expect(page, 2, total == 0, f"K2 の行 {total}")


def change_closing(new_page, who, billing):
    page = login(new_page, who)
    open_path(page, f"/sc-29?code={billing}")
    expect(field(page, "請求先名")).to_have_value("テスト法人 K")
    choose(page, "締め日区分", label="25日")
    return page


def test_IT_16_P19(setup, new_page):
    accountant = keiri(setup)
    billing, _ = corporate(setup)
    with Case("IT-16", "P19") as case:
        page = change_closing(new_page, accountant, billing)
        before = writes(accountant)
        press(page, "請求先を変更")
        shown, actual = message(page, "請求先を変更しました")
        case.step(page, 1)
        party = row(f"SELECT closing_day_type FROM billing_party WHERE billing_code = {q(billing)}")
        added = writes(accountant) - before
        case.expect(page, 1, shown and closings(billing) == ["25日 版2"] * 2 and party == ["25日"] and added == 1,
                    f"画面「{actual}」・医療機関 {closings(billing)}・請求先 {party}・操作記録 +{added} 行")


def test_IT_16_P20(setup, new_page):
    accountant = keiri(setup)
    billing, _ = corporate(setup)
    with Case("IT-16", "P20") as case:
        page = change_closing(new_page, accountant, billing)
        with held(f"SELECT 1 FROM billing_party WHERE billing_code = {q(billing)} FOR UPDATE"):
            status, error = pressed(page, "請求先を変更", "PUT")
            shown, actual = message(page, BUSY, timeout=15000)
            case.step(page, 1)
        case.expect(page, 1, (status, error) == (503, "LOCK_TIMEOUT") and shown
                    and closings(billing) == ["月末 版1"] * 2, f"{status} {error}・画面「{actual}」・{closings(billing)}")


def test_IT_16_P21(setup, new_page):
    accountant = keiri(setup)
    jimu(setup)
    institution = setup.institution()

    def stored():
        return institution_row("invoice_mail_required, version", institution)

    with Case("IT-16", "P21") as case:
        response = put_institution(setup, "営業事務1", institution,
                                   body_of(setup, institution, invoice_mail_required=True))
        status, error, text, whole = problem(response)
        page = paper(new_page(), "営業事務 1 の API-041（請求書郵送要否）の応答", whole)
        case.step(page, 1)
        case.expect(page, 1, (status, error) == (403, "FORBIDDEN") and stored() == ["f", "1"],
                    f"{status} {error}・郵送要否と版 {stored()}")
        page = open_institution(new_page, accountant, institution)
        open_tab(page, "請求の設定")
        check(page, "請求書郵送要否")
        press(page, "請求の設定を変更")
        case.step(page, 2)
        case.expect(page, 2, stored() == ["t", "2"], f"郵送要否と版 {stored()}")


def test_IT_16_P22(setup, new_page):
    clerk = jimu(setup)
    billing = setup.billing()
    setup.institution(billing)
    second = code("H")
    with Case("IT-16", "P22") as case:
        page = login(new_page, clerk)
        open_path(page, "/sc-06")
        fill_institution(page, second, billing)
        status, error = pressed(page, "医療機関を登録", "POST")
        shown, actual = message(page, "医療機関ごとの請求先には、医療機関を 1 つだけ結び付けられます。"
                                      "ほかの請求先か、法人一括の請求先を選んでください")
        case.step(page, 1)
        total = count("medical_institution", "institution_code", second)
        case.expect(page, 1, (status, error) == (422, "BILLING_TYPE_MISMATCH") and shown and total == 0,
                    f"{status} {error}・画面「{actual}」・行 {total}")


def test_IT_16_P23(setup, new_page):
    accountant, clerk = keiri(setup), jimu(setup)
    billing = setup.billing()
    institution = setup.institution(billing)
    with Case("IT-16", "P23") as case:
        clerk_page = open_institution(new_page, clerk, institution)
        page = open_institution(new_page, accountant, institution)
        open_tab(page, "与信限度")
        fill(page, "与信限度額", "600000")
        press(page, "与信限度を設定")
        case.step(page, 1)
        fill(clerk_page, "電話番号", "000-000-0009")
        press(clerk_page, "医療機関を変更")
        case.step(clerk_page, 2)
        limit = row(f"SELECT credit_limit::bigint FROM credit_limit WHERE billing_code = {q(billing)}")
        found = institution_row("version, phone_no", institution)
        case.expect(clerk_page, 1, limit == ["600000"] and found == ["2", "000-000-0009"],
                    f"与信限度 {limit}・医療機関の版と電話番号 {found}")


def test_IT_16_P24(setup, new_page):
    clerk = jimu(setup)
    billing = setup.billing(billing_type="法人一括", closing="20日")
    institution = code("H")
    with Case("IT-16", "P24") as case:
        page = login(new_page, clerk)
        open_path(page, "/sc-06")
        fill_institution(page, institution, billing)
        # 請求先の締め日区分が欄に写ってから登録する
        expect(panel(page, "請求の設定").get_by_label("締め日区分")).to_have_value("20日")
        press(page, "医療機関を登録")
        close_window(page)
        open_tab(page, "納品先")     # 登録できると押せるようになる
        open_tab(page, "請求の設定")
        case.step(page, 1)
        billing_section = panel(page, "請求の設定")
        billing_section.scroll_into_view_if_needed()
        selected = billing_section.get_by_label("締め日区分")
        shown = (selected.input_value() if selected.count() else billing_section.inner_text().replace("\n", " "))
        found = institution_row("closing_day_type, invoice_mail_required, lot_on_invoice, consignment_enabled, "
                                "web_order_enabled, edi_enabled", institution)
        case.expect(page, 1, "20日" in shown and found == ["20日", "f", "f", "f", "f", "f"],
                    f"画面の締め日区分「{shown}」・行 {found}")


def test_IT_16_P26(setup, new_page):
    admin = setup.who("情シス1", "IT_ADMIN", "情シス 1")
    jimu(setup)
    institution = setup.institution(phone_no="000-000-0001")

    def stored():
        return institution_row("web_order_enabled, version", institution)

    with Case("IT-16", "P26") as case:
        page = open_institution(new_page, admin, institution)
        open_tab(page, "Web 注文と EDI")
        check(page, "Web 注文可否")
        press(page, "医療機関を変更")
        case.step(page, 1)
        case.expect(page, 1, stored() == ["t", "2"], f"Web 注文可否と版 {stored()}")
        setup.api("情シス1")
        response = put_institution(setup, "情シス1", institution,
                                   body_of(setup, institution, phone_no="000-000-0002"))
        status, error, text, whole = problem(response)
        page = paper(new_page(), "情シス 1 の API-041（電話番号）の応答", whole)
        case.step(page, 2)
        found = institution_row("phone_no, version", institution)
        case.expect(page, 2, (status, error) == (403, "FORBIDDEN") and found == ["000-000-0001", "2"],
                    f"{status} {error}・電話番号と版 {found}")


def test_IT_16_P27(setup, new_page):
    clerk = jimu(setup)
    partner = code("E", 12)
    setup.institution(name="テスト病院 D", edi_enabled=True, edi_partner_code=partner)
    institution = setup.institution()
    with Case("IT-16", "P27") as case:
        page = open_institution(new_page, clerk, institution)
        open_tab(page, "Web 注文と EDI")
        check(page, "EDI 接続有無")
        fill(page, "EDI 取引先コード", partner)
        status, error = pressed(page, "医療機関を変更", "PUT")
        case.step(page, 1)
        found = institution_row("coalesce(edi_partner_code, '-'), version", institution)
        case.expect(page, 1, error == "DUPLICATE_KEY" and found == ["-", "1"],
                    f"{status} {error}・EDI 取引先コードと版 {found}")


def test_IT_16_P28(setup, new_page):
    admin = setup.who("情シス1", "IT_ADMIN", "情シス 1")
    qa = setup.who("品証1", "QA_REGULATORY", "品証 1")
    institution = setup.institution()
    add_license(setup, institution)

    def logged():
        return psql("SELECT target_key, operation_detail FROM operation_log "
                    f"WHERE user_id = {q(qa.user_id)} AND operation_type = '変更' AND result = '成功' "
                    "ORDER BY log_no")

    before = len(logged().splitlines())
    with Case("IT-16", "P28") as case:
        page = open_institution(new_page, qa, institution)
        open_tab(page, "販売許可")
        panel(page, "販売許可").locator("tbody tr").first.click()
        expect(button(page, "販売許可を変更")).to_be_visible()
        fill(page, "有効期限", "2031-12-31")
        press(page, "販売許可を変更")
        panel(page, "販売許可").scroll_into_view_if_needed()
        case.step(page, 1)
        lines = logged().splitlines()
        added = len(lines) - before
        key, _, detail = lines[-1].partition("|") if added else ("", "", "")
        page = login(new_page, admin)
        open_path(page, "/operation-logs")
        more_field(page, "対象キー").fill(key)
        press(page, "探す")
        page.get_by_role("row").filter(has_text="変更").first.click()
        message(page, "2031-12-31")
        case.step(page, 2)
        case.expect(page, 1, added == 1 and "2030-12-31" in detail and "2031-12-31" in detail,
                    f"変更の操作記録 +{added} 行・操作内容「{detail}」")
