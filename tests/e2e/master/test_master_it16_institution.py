"""結合テスト IT-16（医療機関・納品先・請求先・販売許可の登録と変更）の P1〜P14。

P3 の期待（出荷への反映）は後の feature なので撮るのは操作まで。コードは回ごとに作る。
"""
from __future__ import annotations

from playwright.sync_api import expect

from master_e2e import (CONFLICT, INVALID, NOT_RECORDED, TODAY, Case, browser, button, choose, close_window, code,
                        code_field, field, fill, login, make_user, message, more_field, new_api, new_page, no_operation_log, office,
                        open_path, open_tab, panel, paper, playwright, press, pressed, problem, psql, q, row, scalar,
                        setup, writes)

INSTITUTIONS = "/api/internal/institutions"


def count(table, column, value):
    return scalar(f"SELECT count(*) FROM {table} WHERE {column} = {q(value)}")


def keiri(setup, key="経理1"):
    return setup.who(key, "ACCOUNTING", "経理 " + key[-1])


def jimu(setup, key="営業事務1"):
    return setup.who(key, "SALES_ADMIN", "営業事務 " + key[-1])


def hinsho(setup):
    return setup.who("品証1", "QA_REGULATORY", "品証 1")


def rep(setup):
    return setup.who("営業1", "SALES", "営業 1")


def fill_billing(page, billing, name="テスト病院 M", email=None):
    fill(page, "請求先コード", billing)
    fill(page, "請求先名", name)
    fill(page, "郵便番号", "000-0000")
    fill(page, "住所", "架空の住所")
    if email:
        fill(page, "請求書通知メールアドレス", email)


def fill_institution(page, institution, billing, rep=None, name="テスト病院 M", office_code="S01"):
    open_tab(page, "基本")
    fill(page, "医療機関コード", institution)
    fill(page, "医療機関名", name)
    fill(page, "医療機関名カナ", "テストビョウイン")
    choose(page, "医療機関種別", label="病院")
    choose(page, "担当営業所", value=office_code)
    if rep:
        choose(page, "担当営業", value=rep.employee_no)
    open_tab(page, "請求の設定")
    code_field(page, "請求先", billing)


def fill_destination(page, destination):
    fill(page, "納品先コード", destination)
    fill(page, "納品先名", "架空の納品先")
    fill(page, "納品先の住所", "架空の住所")
    choose(page, "出荷物流センター", value="C01")


def open_institution(new_page, who, institution):
    page = login(new_page, who)
    open_path(page, f"/sc-06?code={institution}")
    open_tab(page, "基本")
    return page


def add_license(setup, institution, valid_to="2030-12-31", valid_from="2028-01-01"):
    api = setup.hinsho()
    kind = psql("SELECT license_type_code FROM license_kind ORDER BY license_type_code LIMIT 1")
    response = api.call("POST", f"{INSTITUTIONS}/{institution}/licenses", {
        "license_type_code": kind, "valid_from": valid_from, "valid_to": valid_to, "license_no": "架空-0001",
        "verified_on": TODAY})
    assert response.status in (200, 201, 204), (response.status, response.text())
    return kind


def test_IT_16_P01(setup, new_page):
    accountant, clerk, qa = keiri(setup), jimu(setup), hinsho(setup)
    sales = rep(setup)
    billing, institution = code("B"), code("H")
    destination = institution + "-01"
    before = writes(accountant, clerk, qa)
    with Case("IT-16", "P1") as case:
        page = login(new_page, accountant)
        open_path(page, "/sc-29")
        fill_billing(page, billing)
        press(page, "請求先を登録")
        message(page, "請求先を登録しました")
        case.step(page, 1)

        clerk_page = login(new_page, clerk)
        open_path(clerk_page, "/sc-21")
        press(clerk_page, "新しく登録")
        expect(button(clerk_page, "医療機関を登録")).to_be_visible()  # 前の画面の欄に打たないよう、移った先を待つ
        fill_institution(clerk_page, institution, billing, sales)
        press(clerk_page, "医療機関を登録")
        close_window(clerk_page)
        open_tab(clerk_page, "納品先")
        fill_destination(clerk_page, destination)
        press(clerk_page, "納品先を足す")
        case.step(clerk_page, 2)

        page = open_institution(new_page, accountant, institution)
        open_tab(page, "与信限度")
        fill(page, "与信限度額", "500000")
        press(page, "与信限度を設定")
        case.step(page, 3)

        page = open_institution(new_page, qa, institution)
        open_tab(page, "販売許可")
        choose(page, "許可種別", index=1)
        fill(page, "有効開始日", "2028-01-01")
        fill(page, "有効期限", "2030-12-31")
        fill(page, "許可番号", "架空-0001")
        press(page, "販売許可を登録")
        case.step(page, 4)

        counts = [count("billing_party", "billing_code", billing),
                  count("medical_institution", "institution_code", institution),
                  count("delivery_destination", "destination_code", destination),
                  count("credit_limit", "billing_code", billing),
                  count("sales_license", "institution_code", institution)]
        open_path(clerk_page, "/sc-21")
        more_field(clerk_page.get_by_role("search").first, "医療機関コード").fill(institution)
        press(clerk_page, "探す")
        listed = clerk_page.get_by_role("row").filter(has_text=institution)
        expect(listed).to_have_count(1)
        shown = listed.count() == 1
        case.expect(clerk_page, 1, counts == [1, 1, 1, 1, 1] and shown,
                    f"行 {counts}（請求先・医療機関・納品先・与信限度・販売許可）・一覧に出た {shown}")
        added = writes(accountant, clerk, qa) - before
        case.expect(clerk_page, 2, added == 5, f"操作記録 +{added} 行")


def test_IT_16_P02(setup, new_page):
    accountant = keiri(setup)
    billing = setup.billing()
    institution = setup.institution(billing)
    with Case("IT-16", "P2") as case:
        page = open_institution(new_page, accountant, institution)
        open_tab(page, "与信限度")
        fill(page, "与信限度額", "-1")
        press(page, "与信限度を設定")
        shown, actual = message(page, INVALID)
        case.step(page, 1)
        case.expect(page, 1, shown and count("credit_limit", "billing_code", billing) == 0,
                    f"画面「{actual}」・与信限度の行 {count('credit_limit', 'billing_code', billing)}")
        close_window(page)
        fill(page, "与信限度額", "0")
        press(page, "与信限度を設定")
        shown, actual = message(page, "与信限度を登録しました")
        case.step(page, 2)
        found = row(f"SELECT credit_limit::bigint FROM credit_limit WHERE billing_code = {q(billing)}")
        case.expect(page, 2, shown and found == ["0"], f"画面「{actual}」・与信限度 {found}")


def test_IT_16_P03(setup, new_page):
    clerk = jimu(setup)
    institution = setup.institution()
    with Case("IT-16", "P3") as case:
        page = open_institution(new_page, clerk, institution)
        open_tab(page, "90 日未満の了承")
        choose(page, "了承状態", label="了承")
        fill(page, "了承日", TODAY)
        fill(page, "了承者役職", "手術部 部長")
        press(page, "了承を登録")
        case.step(page, 1)
        found = row("SELECT consent_status, updated_by FROM short_expiry_consent "
                    f"WHERE institution_code = {q(institution)}")
        assert found == ["了承", clerk.user_id], found


def test_IT_16_P04(setup, new_page):
    clerk = jimu(setup)
    institution = setup.institution()
    with Case("IT-16", "P4") as case:
        page = open_institution(new_page, clerk, institution)
        open_tab(page, "90 日未満の了承")
        choose(page, "了承状態", label="了承")
        press(page, "了承を登録")
        shown, actual = message(page, INVALID)
        case.step(page, 1)
        total = count("short_expiry_consent", "institution_code", institution)
        case.expect(page, 1, shown and total == 0, f"画面「{actual}」・了承の行 {total}")


def test_IT_16_P05(setup, new_page):
    clerk, sales = jimu(setup), rep(setup)
    billing = setup.billing(billing_type="法人一括", closing="月末")
    institution = code("H")
    with Case("IT-16", "P5") as case:
        page = login(new_page, clerk)
        open_path(page, "/sc-21")
        press(page, "新しく登録")
        expect(button(page, "医療機関を登録")).to_be_visible()  # 前の画面の欄に打たないよう、移った先を待つ
        fill_institution(page, institution, billing, sales)
        posts = []
        page.on("request", lambda r: posts.append(r.url)
                if r.method == "POST" and r.url.endswith(INSTITUTIONS) else None)
        button(page, "医療機関を登録").dblclick()
        page.wait_for_load_state("networkidle")
        case.step(page, 1)
        open_path(page, "/sc-06")
        fill_institution(page, institution, billing, sales)
        press(page, "医療機関を登録")
        _, actual = message(page, "がもう登録されています")
        total = count("medical_institution", "institution_code", institution)
        case.expect(page, 1, "コードがもう登録されています" in actual and total == 1,
                    f"POST {len(posts)} 回・画面「{actual}」・行 {total}")


def test_IT_16_P06(setup, new_page):
    clerk = jimu(setup)
    institution = setup.institution()
    for number in range(1, 40):
        setup.destination(institution, number)

    def total():
        return count("delivery_destination", "institution_code", institution)

    with Case("IT-16", "P6") as case:
        page = open_institution(new_page, clerk, institution)
        open_tab(page, "納品先")
        fill_destination(page, f"{institution}-40")
        press(page, "納品先を足す")
        panel(page, "納品先").scroll_into_view_if_needed()
        case.step(page, 1)
        case.expect(page, 1, total() == 40, f"納品先 {total()} 件")
        close_window(page)
        fill_destination(page, f"{institution}-41")
        press(page, "納品先を足す")
        shown, actual = message(page, "1 つの医療機関に置ける納品先は 40 までです。使わない納品先を停止にしてください")
        case.step(page, 2)
        case.expect(page, 2, shown and total() == 40, f"画面「{actual}」・納品先 {total()} 件")


def test_IT_16_P07(setup, new_page):
    clerk, sales = jimu(setup), rep(setup)
    billing, institution, gone = setup.billing(), code("H"), code("X", 4)
    office(gone, "架空の消える営業所")
    with Case("IT-16", "P7") as case:
        page = login(new_page, clerk)
        open_path(page, "/sc-06")
        fill_institution(page, institution, billing, sales, office_code=gone)
        psql(f"DELETE FROM sales_office WHERE office_code = {q(gone)}")
        press(page, "医療機関を登録")
        _, actual = message(page, "マスタにありません。探して選び直してください")
        case.step(page, 1)
        total = count("medical_institution", "institution_code", institution)
        case.expect(page, 1, "請求先か担当営業所か担当営業がマスタにありません" in actual and total == 0,
                    f"画面「{actual}」・行 {total}")


def test_IT_16_P08(setup, new_page):
    jimu(setup)
    institution = setup.institution()
    kind = add_license(setup, institution)

    def valid_to():
        return psql(f"SELECT valid_to FROM sales_license WHERE institution_code = {q(institution)}")

    with Case("IT-16", "P8") as case:
        response = setup.api("営業事務1").call(
            "PUT", f"{INSTITUTIONS}/{institution}/licenses/{kind}/2028-01-01",
            {"version": 1, "valid_to": "2031-12-31", "license_no": "架空-0001", "verified_on": TODAY})
        status, error, text, whole = problem(response)
        page = paper(new_page(), "営業事務 1 の販売許可の変更の API の応答", whole)
        case.step(page, 1)
        case.expect(page, 1, (status, error) == (403, "FORBIDDEN") and text.startswith("この操作をする権限がありません")
                    and valid_to() == "2030-12-31", f"{status} {error}「{text}」・有効期限 {valid_to()}")


def test_IT_16_P09(setup, new_page):
    first, second = jimu(setup), jimu(setup, "営業事務2")
    sales = rep(setup)
    institution = setup.institution()

    def stored():
        return row("SELECT version, coalesce(phone_no, '') FROM medical_institution "
                   f"WHERE institution_code = {q(institution)}")

    before = stored()
    with Case("IT-16", "P9") as case:
        page1, page2 = open_institution(new_page, first, institution), open_institution(new_page, second, institution)
        case.step(page1, 1)
        choose(page1, "担当営業", value=sales.employee_no)
        press(page1, "医療機関を変更")
        case.step(page1, 2)
        fill(page2, "電話番号", "000-000-0002")
        status, error = pressed(page2, "医療機関を変更", "PUT")
        shown, actual = message(page2, CONFLICT)
        case.step(page2, 3)
        case.expect(page2, 1, (status, error) == (409, "VERSION_CONFLICT") and shown,
                    f"{status} {error}・画面「{actual}」")
        case.expect(page2, 2, stored() == ["2", before[1]], f"版と電話番号 {stored()}")


def test_IT_16_P10(setup, new_page):
    clerk, sales = jimu(setup), rep(setup)
    billing, institution = setup.billing(), code("H")
    with Case("IT-16", "P10") as case:
        page = login(new_page, clerk)
        open_path(page, "/sc-06")
        fill_institution(page, institution, billing, sales)
        with no_operation_log(clerk):
            press(page, "医療機関を登録")
            shown, actual = message(page, NOT_RECORDED)
            case.step(page, 1)
        case.expect(page, 1, shown, f"画面「{actual}」")
        totals = [count("medical_institution", "institution_code", institution),
                  count("delivery_destination", "institution_code", institution)]
        case.expect(page, 2, totals == [0, 0], f"医療機関と納品先の行 {totals}")


def test_IT_16_P11(setup, new_page):
    accountant = keiri(setup)
    billing = code("B")
    with Case("IT-16", "P11") as case:
        page = login(new_page, accountant)
        open_path(page, "/sc-29")
        fill_billing(page, billing, email="invoice.example")
        press(page, "請求先を登録")
        shown, actual = message(page, INVALID)
        case.step(page, 1)
        total = count("billing_party", "billing_code", billing)
        case.expect(page, 1, shown and total == 0, f"画面「{actual}」・行 {total}")


def test_IT_16_P12(setup, new_page):
    accountant = keiri(setup)
    billing = setup.billing()
    with Case("IT-16", "P12") as case:
        page = login(new_page, accountant)
        open_path(page, "/sc-29")
        fill_billing(page, billing)
        press(page, "請求先を登録")
        shown, actual = message(page, "同じ請求先コードがもう登録されています")
        case.step(page, 1)
        total = count("billing_party", "billing_code", billing)
        case.expect(page, 1, shown and total == 1, f"画面「{actual}」・行 {total}")


def test_IT_16_P13(setup, new_page):
    first, second = keiri(setup), keiri(setup, "経理2")
    billing = setup.billing()
    with Case("IT-16", "P13") as case:
        pages = [login(new_page, first), login(new_page, second)]
        for page in pages:
            open_path(page, f"/sc-29?code={billing}")
            expect(field(page, "請求先名")).to_have_value("テスト請求先")
        page1, page2 = pages
        case.step(page1, 1)
        fill(page1, "振込名義カナ", "テストビョウイン")
        press(page1, "請求先を変更")
        fill(page2, "住所", "架空の住所 2")
        status, error = pressed(page2, "請求先を変更", "PUT")
        shown, actual = message(page2, CONFLICT)
        case.step(page2, 2)
        found = row(f"SELECT version, address FROM billing_party WHERE billing_code = {q(billing)}")
        case.expect(page2, 1, (status, error) == (409, "VERSION_CONFLICT") and shown and found == ["2", "架空の住所"],
                    f"{status} {error}・画面「{actual}」・版と住所 {found}")


def test_IT_16_P14(setup, new_page):
    rep(setup)
    billing, institution = setup.billing(), code("H")
    with Case("IT-16", "P14") as case:
        response = setup.api("営業1").call("POST", INSTITUTIONS, {
            "institution_code": institution, "institution_name": "テスト病院", "institution_name_kana": "テストビョウイン",
            "institution_type": "病院", "billing_code": billing, "office_code": "S01", "closing_day_type": "月末",
            "trade_status": "取引中"})
        status, error, text, whole = problem(response)
        page = paper(new_page(), "営業の医療機関の登録の API の応答", whole)
        case.step(page, 1)
        total = count("medical_institution", "institution_code", institution)
        case.expect(page, 1, (status, error) == (403, "FORBIDDEN") and total == 0,
                    f"{status} {error}「{text}」・行 {total}")
