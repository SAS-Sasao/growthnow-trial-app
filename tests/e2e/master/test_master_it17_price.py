"""結合テスト IT-17（商品マスタと契約単価マスタの保守）。

P17 と、P8・P22・P23 の受注明細の単価の期待は、受注（後の feature）が要るので結び付けない。
コードは回ごとに作る。
"""
from __future__ import annotations

import re

from playwright.sync_api import expect

from master_e2e import (AUDIT, BUSY, COLS, CONFLICT, INVALID, NOT_RECORDED, Case, browser, button, choose, close_window,
                        code, code_field, confirm_dialog, field, fill, gtin, held, login, make_user, message, new_api, new_page, paper,
                        no_operation_log, office, open_path, playwright, press, pressed, problem, psql, q, row, scalar,
                        section, setup, trigger, wait_until, writes)

PRODUCTS = "/api/internal/products"
CONTRACTS = "/api/internal/contract-prices"


def shohin(setup, key="商品部1"):
    return setup.who(key, "PRODUCT", "商品部 " + key[-1])


def jimu(setup, key="営業事務1", office_code="S01"):
    return setup.who(key, "SALES_ADMIN", "営業事務 " + key[-1], office_code)


def shocho(setup, key="所長1", office_code="S01"):
    return setup.who(key, "BRANCH_MANAGER", "所長 " + key[-1], office_code)


def count(table, product):
    return scalar(f"SELECT count(*) FROM {table} WHERE product_code = {q(product)}")


def lines(sql):
    found = psql(sql)
    return found.split("\n") if found else []


def standards(product):
    return lines("SELECT valid_from || '〜' || valid_to || ' ' || standard_price FROM standard_price "
                 f"WHERE product_code = {q(product)} ORDER BY valid_from")


def contracts(institution, product):
    return lines("SELECT valid_from || '〜' || valid_to || ' ' || contract_price || ' ' || approval_status "
                 f"FROM contract_price WHERE institution_code = {q(institution)} AND product_code = {q(product)} "
                 "ORDER BY valid_from")


def state(institution, product, valid_from="2028-03-01"):
    return row("SELECT approval_status, version, contract_price FROM contract_price "
               f"WHERE institution_code = {q(institution)} AND product_code = {q(product)} "
               f"AND valid_from = {q(valid_from)}")


def fill_product(page, product, name="テスト品 Z", class_code="03", barcode=None, units="10", tax="T010"):
    fill(page, "商品コード", product)
    fill(page, "商品名", name)
    choose(page, "医療機器分類", value=class_code)
    fill(page, "GS1 バーコード番号", gtin() if barcode is None else barcode)
    choose(page, "税区分", value=tax)
    fill(page, "販売単位", "箱")
    fill(page, "最小単位", "個")
    fill(page, "入数", units)


def open_new_product(new_page, who):
    page = login(new_page, who)
    open_path(page, "/sc-07")
    expect(field(page, "商品コード")).to_be_visible()
    return page


def open_product(new_page, who, product):
    page = login(new_page, who)
    open_path(page, f"/sc-07?code={product}")
    expect(field(page, "商品コード")).to_have_value(product)
    return page


def add_price(page, valid_from, price, valid_to=None):
    """標準単価の履歴のタブを開いて、足す標準単価を入れる。"""
    page.get_by_role("tab", name=re.compile("^標準単価の履歴")).click()
    part = section(page, "標準単価の履歴")
    part.get_by_role("textbox", name="適用開始日").fill(valid_from)
    part.get_by_role("textbox", name="標準単価").last.fill(price)
    if valid_to:
        part.get_by_role("textbox", name="適用終了日").fill(valid_to)


def send_price(page, answer="はい"):
    """「標準単価を足す」を押し、確認の窓で答える。「はい」なら API の応答 (状態コード, code) を返す。"""
    button(page, "標準単価を足す").click()
    asked = page.get_by_role("alertdialog", name=re.compile("確認"))
    expect(asked).to_contain_text("標準単価を足します。足した標準単価は直せません。足しますか")
    choice = asked.get_by_role("button", name=re.compile("^" + answer))
    if answer != "はい":
        return choice.click()
    with page.expect_response(lambda r: r.request.method == "POST" and "/standard-prices" in r.url, timeout=20000) as info:
        choice.click()
    response = info.value
    page.wait_for_load_state("networkidle")
    return response.status, response.json().get("code") if response.status >= 400 else None


def open_contract(new_page, who, institution, product, valid_from="2028-03-01"):
    page = login(new_page, who)
    open_path(page, f"/sc-08?institution={institution}&product={product}&from={valid_from}")
    expect(section(page, "同じ組の履歴")).to_be_visible()
    return page


def open_new_contract(new_page, who):
    page = login(new_page, who)
    open_path(page, "/sc-08")
    expect(section(page, "契約単価")).to_be_visible()
    return page


def fill_contract(page, institution, product, valid_from, price, valid_to=None):
    form = section(page, "契約単価")
    code_field(form, "医療機関", institution)
    code_field(form, "商品", product)
    fill(page, "適用開始日", valid_from)
    if valid_to:
        fill(page, "適用終了日", valid_to)
    fill(page, "契約単価", price)


def approve(page):
    button(page, "承認して当てる").click()
    confirm_dialog(page)
    page.wait_for_load_state("networkidle")


def pair(setup, **contract_args):
    """テスト病院 A と、2028-02-01 から 30,000 円の商品。"""
    institution = setup.institution(name="テスト病院 A")
    product = setup.product()
    return institution, product


# ---------------------------------------------------------------- 商品
def test_IT_17_P01(setup, new_page):
    who = shohin(setup)
    product, barcode = code("P"), gtin()
    with Case("IT-17", "P1") as case:
        page = login(new_page, who)
        open_path(page, "/sc-21")
        page.get_by_role("tab", name="商品").or_(button(page, "商品")).first.click()
        press(page, "新しく登録")
        expect(button(page, "商品を登録")).to_be_visible()  # 前の画面の欄に打たないよう、移った先を待つ
        fill_product(page, product, barcode=barcode)
        press(page, "商品を登録")
        case.step(page, 1)
        close_window(page)  # 閉じると、登録した商品を変更で開いた画面に替わる
        expect(button(page, "商品を変更")).to_be_visible()
        add_price(page, "2028-02-01", "30000.00")
        answer = send_price(page)  # 返事が来る前に次の画面を開くと、送信が途中で切れる
        assert answer == (201, None), answer
        case.step(page, 2)
        open_path(page, "/sc-21")
        page.get_by_role("tab", name="商品").or_(button(page, "商品")).first.click()
        fill(page, "商品コード", product)
        press(page, "探す")
        found_rows = page.get_by_role("row").filter(has_text=product)
        found_rows.first.wait_for()  # 結果の描画を待つ
        listed = found_rows.count()
        counts = [count("product", product), count("standard_price", product)]
        case.expect(page, 1, counts == [1, 1] and listed == 1,
                    f"商品と標準単価の行 {counts}・一覧の行 {listed}")


def register_fails(setup, new_page, pattern, text, before_submit=None, **product_args):
    who = shohin(setup)
    product = code("P")
    with Case("IT-17", pattern) as case:
        page = open_new_product(new_page, who)
        fill_product(page, product, **product_args)
        if before_submit:
            before_submit()
        press(page, "商品を登録")
        shown, actual = message(page, text)
        case.step(page, 1)
        total = count("product", product)
        case.expect(page, 1, shown and total == 0, f"画面「{actual}」・行 {total}")


def test_IT_17_P02(setup, new_page):
    register_fails(setup, new_page, "P2",
                   "高度管理医療機器は GS1 バーコード番号が無いと登録できません。GS1 バーコード番号を入れてください",
                   barcode="")


def test_IT_17_P03(setup, new_page):
    who = shohin(setup)
    product = code("P")
    with Case("IT-17", "P3") as case:
        page = open_new_product(new_page, who)
        fill_product(page, product, units="0")
        press(page, "商品を登録")
        shown, actual = message(page, INVALID)
        case.step(page, 1)
        total = count("product", product)
        case.expect(page, 1, shown and total == 0, f"画面「{actual}」・行 {total}")
        close_window(page)
        fill(page, "入数", "1")
        press(page, "商品を登録")
        shown, actual = message(page, "商品を登録しました")
        case.step(page, 2)
        total = count("product", product)
        case.expect(page, 2, shown and total == 1, f"画面「{actual}」・行 {total}")


def test_IT_17_P04(setup, new_page):
    who = shohin(setup)
    product, barcode = code("P"), gtin()
    with Case("IT-17", "P4") as case:
        page = open_new_product(new_page, who)
        fill_product(page, product, barcode=barcode)
        button(page, "商品を登録").dblclick()
        page.wait_for_load_state("networkidle")
        case.step(page, 1)
        open_path(page, "/sc-07")
        fill_product(page, product, barcode=barcode)
        press(page, "商品を登録")
        _, actual = message(page, "がもう登録されています")
        total = count("product", product)
        case.expect(page, 1, "同じ商品コードか GS1 バーコード番号がもう登録されています" in actual and total == 1,
                    f"画面「{actual}」・行 {total}")


def test_IT_17_P05(setup, new_page):
    tax = code("9", 4)
    psql(f"INSERT INTO tax_type (tax_code, valid_from, valid_to, tax_name, tax_rate, accounting_tax_code, {COLS}) VALUES "
         f"({q(tax)}, '2019-10-01', '9999-12-31', '架空の消える税区分', 10, 'T0', {AUDIT})")
    try:
        register_fails(setup, new_page, "P5", "税区分がマスタにありません。探して選び直してください",
                       before_submit=lambda: psql(f"DELETE FROM tax_type WHERE tax_code = {q(tax)}"), tax=tax)
    finally:
        psql(f"DELETE FROM tax_type WHERE tax_code = {q(tax)}")


def test_IT_17_P06(setup, new_page):
    first, second = shohin(setup), shohin(setup, "商品部2")
    product = setup.product()
    with Case("IT-17", "P6") as case:
        page1, page2 = open_product(new_page, first, product), open_product(new_page, second, product)
        case.step(page1, 1)
        fill(page1, "商品名", "テスト品 Z 改")
        press(page1, "商品を変更")
        fill(page2, "入数", "20")
        status, error = pressed(page2, "商品を変更", "PUT")
        shown, actual = message(page2, CONFLICT)
        case.step(page2, 2)
        case.expect(page2, 1, (status, error) == (409, "VERSION_CONFLICT") and shown,
                    f"{status} {error}・画面「{actual}」")
        found = row(f"SELECT version, units_per_sales_unit FROM product WHERE product_code = {q(product)}")
        case.expect(page2, 2, found == ["2", "10"], f"版と入数 {found}")


def test_IT_17_P07(setup, new_page):
    who = shohin(setup)
    product = code("P")
    with Case("IT-17", "P7") as case:
        page = open_new_product(new_page, who)
        fill_product(page, product)
        with no_operation_log(who):
            press(page, "商品を登録")
            shown, actual = message(page, NOT_RECORDED)
            case.step(page, 1)
        totals = [count("product", product), count("standard_price", product)]
        case.expect(page, 1, shown and totals == [0, 0], f"画面「{actual}」・商品と標準単価の行 {totals}")


# ---------------------------------------------------------------- 契約単価
def test_IT_17_P08(setup, new_page):
    clerk, manager = jimu(setup), shocho(setup)
    institution, product = pair(setup)
    with Case("IT-17", "P8") as case:
        page = open_new_contract(new_page, clerk)
        fill_contract(page, institution, product, "2028-03-01", "27000.00", "2028-12-31")
        press(page, "契約単価を登録")
        registered, first = message(page, "契約単価を登録しました。営業所長の承認の後に受注に当たります")
        case.step(page, 1)
        entered = state(institution, product)[:1]
        page = open_contract(new_page, manager, institution, product)
        approve(page)
        approved, second = message(page, "承認しました。適用開始日から受注に当たります")
        case.step(page, 2)
        found = state(institution, product)
        total = len(contracts(institution, product))
        case.expect(page, 1, registered and approved and entered == ["入力"] and found[:1] == ["承認"] and total == 1,
                    f"画面「{first}」「{second}」・状態 {entered} → {found[:1]}・行 {total}")


def test_IT_17_P09(setup, new_page):
    clerk, manager = jimu(setup), shocho(setup)
    institution, product = pair(setup)
    setup.contract(institution, product, "2028-03-01", "2700.00")
    with Case("IT-17", "P9") as case:
        page = open_contract(new_page, manager, institution, product)
        fill(page, "差し戻し理由", "単価の桁の誤り")
        press(page, "差し戻す")
        shown, actual = message(page, "差し戻しました")
        case.step(page, 1)
        rejected = state(institution, product)[:1]
        page = open_contract(new_page, clerk, institution, product)
        fill(page, "契約単価", "27000.00")
        press(page, "契約単価を変更")
        case.step(page, 2)
        found = state(institution, product)
        case.expect(page, 1, shown and rejected == ["差し戻し"] and found[0] == "入力" and found[2] == "27000.00",
                    f"画面「{actual}」・差し戻しの後 {rejected}・直した後 {found}")


def test_IT_17_P10(setup, new_page):
    clerk = jimu(setup)
    institution, product = pair(setup)
    path = setup.contract(institution, product, "2028-03-01", "27000.00")
    with Case("IT-17", "P10") as case:
        # 操作 2 で使う、承認の前に開いた画面（入力の状態）
        before = open_contract(new_page, clerk, institution, product)
        response = setup.shocho().call("POST", path + "/approve", {"version": 1})
        assert response.status in (200, 201, 204), response.text()
        # 1: 承認した契約単価を開くと、単価の入力欄と変更のボタンが出ない
        page = open_contract(new_page, clerk, institution, product)
        case.step(page, 1)
        boxes = page.get_by_role("textbox", name="契約単価")
        editable = sum(1 for i in range(boxes.count()) if boxes.nth(i).is_editable())
        buttons = page.get_by_role("button", name="契約単価を変更").count()
        case.expect(page, 1, editable == 0 and buttons == 0, f"書ける単価の入力欄 {editable}・変更のボタン {buttons}")
        # 2: 承認の前に開いた画面から保存すると版の衝突になる
        fill(before, "契約単価", "26000.00")
        press(before, "契約単価を変更")
        shown, actual = message(before, "他の人が先に更新しました。読み直してから、もう一度操作してください")
        case.step(before, 2)
        found = state(institution, product)
        case.expect(before, 2, shown and found[2:] == ["27000.00"], f"画面「{actual}」・行 {found}")
        # 3: 今の版で API-059 を呼ぶと PRICE_NOT_EDITABLE
        status, error, text, whole = problem(setup.jimu().call(
            "PUT", path, {"version": int(found[1]), "contract_price": 26000.00}))
        sheet = paper(new_page(), "契約単価変更（API-059・今の版で呼ぶ）", whole)
        case.step(sheet, 3)
        after = state(institution, product)
        case.expect(sheet, 3, status == 422 and error == "PRICE_NOT_EDITABLE"
                    and "承認した契約単価は直せません。新しい適用開始日で登録してください" in text
                    and after[2:] == ["27000.00"], f"{status} {error}「{text}」・行 {after}")


def test_IT_17_P11(setup, new_page):
    manager = shocho(setup)
    jimu(setup)
    institution, product = pair(setup)
    setup.contract(institution, product, "2028-03-01", "27000.00")
    with Case("IT-17", "P11") as case:
        # 版はそのままで承認の状態だけを変え、状態の確かめ(版の確かめの後)に当てる
        page = open_contract(new_page, manager, institution, product)
        psql(f"UPDATE contract_price SET approval_status = '承認', approved_by = {q(manager.user_id)}, "
             f"approved_at = now() WHERE institution_code = {q(institution)} AND product_code = {q(product)}")
        approve(page)
        shown, actual = message(page, "この契約単価は承認待ちではありません。最新の内容を読み直してください")
        case.step(page, 1)
        found = state(institution, product)
        case.expect(page, 1, shown and found[:1] == ["承認"], f"画面「{actual}」・行 {found}")


def test_IT_17_P12(setup, new_page):
    clerk = jimu(setup)
    institution, product = pair(setup)
    setup.contract(institution, product, "2028-03-01", "27000.00", approve=True)
    with Case("IT-17", "P12") as case:
        page = open_new_contract(new_page, clerk)
        fill_contract(page, institution, product, "2028-03-01", "26000.00")
        press(page, "契約単価を登録")
        shown, actual = message(page, "同じ医療機関・商品・適用開始日の契約単価がもうあります。"
                                      "適用開始日を変えるか、もうある契約単価を開いて直してください")
        case.step(page, 1)
        total = len(contracts(institution, product))
        case.expect(page, 1, shown and total == 1, f"画面「{actual}」・行 {total}")


def test_IT_17_P13(setup, new_page):
    clerk = jimu(setup)
    institution, product = pair(setup)
    with Case("IT-17", "P13") as case:
        page = open_new_contract(new_page, clerk)
        seen = []
        for number, price in enumerate(["0.00", "-0.01", "100.001"], start=1):
            fill_contract(page, institution, product, "2028-03-01", price)
            press(page, "契約単価を登録")
            shown, actual = message(page, INVALID)
            case.step(page, number)
            seen.append(shown)
            close_window(page)
        total = len(contracts(institution, product))
        case.expect(page, 1, all(seen) and total == 0, f"画面の文が出た {seen}「{actual}」・行 {total}")
        fill_contract(page, institution, product, "2028-03-01", "0.01")
        press(page, "契約単価を登録")
        message(page, "契約単価を登録しました。営業所長の承認の後に受注に当たります")
        case.step(page, 4)
        found = state(institution, product)
        case.expect(page, 2, found[:1] == ["入力"] and found[2:] == ["0.01"], f"行 {found}")


def test_IT_17_P14(setup, new_page):
    clerk = jimu(setup)
    product = setup.product()
    with Case("IT-17", "P14") as case:
        page = open_new_contract(new_page, clerk)
        fill_contract(page, "H999999999", product, "2028-03-01", "27000.00")
        press(page, "契約単価を登録")
        shown, actual = message(page, "医療機関がマスタにありません。探して選び直してください")
        case.step(page, 1)
        total = count("contract_price", product)
        case.expect(page, 1, shown and total == 0, f"画面「{actual}」・行 {total}")


def test_IT_17_P15(setup, new_page):
    first, second = jimu(setup), jimu(setup, "営業事務2")
    institution, product = pair(setup)
    setup.contract(institution, product, "2028-03-01", "27000.00")
    with Case("IT-17", "P15") as case:
        page1 = open_contract(new_page, first, institution, product)
        page2 = open_contract(new_page, second, institution, product)
        case.step(page1, 1)
        fill(page1, "契約単価", "26000.00")
        press(page1, "契約単価を変更")
        fill(page2, "契約単価", "25000.00")
        status, error = pressed(page2, "契約単価を変更", "PUT")
        shown, actual = message(page2, CONFLICT)
        case.step(page2, 2)
        found = state(institution, product)
        case.expect(page2, 1, (status, error) == (409, "VERSION_CONFLICT") and shown
                    and found[1:] == ["2", "26000.00"], f"{status} {error}・画面「{actual}」・行 {found}")


def test_IT_17_P16(setup, new_page):
    jimu(setup)
    institution, product = pair(setup)
    path = setup.contract(institution, product, "2028-03-01", "27000.00")
    with Case("IT-17", "P16") as case:
        status, error, text, whole = problem(setup.api("営業事務1").call("POST", path + "/approve", {"version": 1}))
        page = open_contract(new_page, setup.users["営業事務1"], institution, product)
        case.step(page, 1)
        found = state(institution, product)
        case.expect(page, 1, (status, error) == (403, "FORBIDDEN") and found[:1] == ["入力"],
                    f"{whole}・行 {found}")


def test_IT_17_P19(setup, new_page):
    who = shohin(setup)
    product = setup.product()
    with Case("IT-17", "P19") as case:
        page = open_product(new_page, who, product)
        add_price(page, "2028-04-01", "31000.00")
        send_price(page)
        case.step(page, 1)
        close_window(page)
        versions = ["2028-02-01〜2028-03-31 30000.00", "2028-04-01〜9999-12-31 31000.00"]
        answer = setup.api("商品部1").call("GET", f"{PRODUCTS}/{product}").text()
        case.expect(page, 1, standards(product) == versions and "9999-12-31" not in answer,
                    f"版 {standards(product)}・応答に 9999-12-31 {'9999-12-31' in answer}")
        answers = []
        for number, (valid_from, price) in enumerate([("2028-04-01", "30500.00"), ("2028-03-01", "29000.00")],
                                                     start=2):
            add_price(page, valid_from, price)
            status, error = send_price(page)
            shown, actual = message(page, "同じ期間に始まる単価がもうあります")
            case.step(page, number)
            close_window(page)
            answers.append((status, error, shown))
        case.expect(page, 2, answers == [(422, "PRICE_PERIOD_OVERLAP", True)] * 2 and standards(product) == versions,
                    f"応答 {answers}「{actual}」・版 {standards(product)}")


def test_IT_17_P20(setup, new_page):
    clerk, manager = jimu(setup), shocho(setup)
    institution, product = pair(setup)
    setup.contract(institution, product, "2028-03-01", "27000.00", valid_to="2028-12-31", approve=True)
    with Case("IT-17", "P20") as case:
        page = open_new_contract(new_page, clerk)
        fill_contract(page, institution, product, "2028-05-01", "26000.00")
        press(page, "契約単価を登録")
        page = open_contract(new_page, manager, institution, product, "2028-05-01")
        approve(page)
        message(page, "承認しました。適用開始日から受注に当たります")
        case.step(page, 1)
        found = contracts(institution, product)
        case.expect(page, 1, found == ["2028-03-01〜2028-04-30 27000.00 承認",
                                       "2028-05-01〜9999-12-31 26000.00 承認"], f"版 {found}")


def test_IT_17_P21(setup, new_page):
    who = shohin(setup)
    barcode, other = gtin(), gtin()
    setup.product(gtin=barcode)
    product = setup.product(gtin=other)
    with Case("IT-17", "P21") as case:
        page = open_product(new_page, who, product)
        fill(page, "GS1 バーコード番号", barcode)
        status, error = pressed(page, "商品を変更", "PUT")
        case.step(page, 1)
        found = psql(f"SELECT gtin FROM product WHERE product_code = {q(product)}")
        case.expect(page, 1, error == "DUPLICATE_KEY" and found == other,
                    f"{status} {error}・番号が変わらない {found == other}")


def test_IT_17_P22(setup, new_page):
    who = shohin(setup)
    product = setup.product(price=None)
    setup.standard(product, "2027-04-01", "1500.00")
    setup.standard(product, "2027-10-01", "1600.00")
    with Case("IT-17", "P22") as case:
        page = open_product(new_page, who, product)
        add_price(page, "2028-04-01", "1700.00")
        send_price(page)
        case.step(page, 1)
        found = standards(product)
        case.expect(page, 1, found == ["2027-04-01〜2027-09-30 1500.00", "2027-10-01〜2028-03-31 1600.00",
                                       "2028-04-01〜9999-12-31 1700.00"], f"版 {found}")


def test_IT_17_P23(setup, new_page):
    manager = shocho(setup)
    jimu(setup)
    institution, product = pair(setup)
    setup.contract(institution, product, "2027-04-01", "1000.00", valid_to="2027-09-30", approve=True)
    setup.contract(institution, product, "2027-10-01", "1100.00", approve=True)
    setup.contract(institution, product, "2028-04-01", "1200.00")
    with Case("IT-17", "P23") as case:
        page = open_contract(new_page, manager, institution, product, "2028-04-01")
        approve(page)
        case.step(page, 1)
        found = contracts(institution, product)
        case.expect(page, 1, found == ["2027-04-01〜2027-09-30 1000.00 承認", "2027-10-01〜2028-03-31 1100.00 承認",
                                       "2028-04-01〜9999-12-31 1200.00 承認"], f"版 {found}")


def test_IT_17_P24(setup, new_page):
    east, west = code("E", 4), code("W", 4)
    office(east, "架空の東営業所")
    office(west, "架空の西営業所")
    jimu(setup, office_code=east)
    other = shocho(setup, "所長2", west)
    institution = setup.institution(name="テスト病院 A", office_code=east)
    product = setup.product()
    path = setup.contract(institution, product, "2028-03-01", "27000.00")
    with Case("IT-17", "P24") as case:
        api = setup.api("所長2")
        answers = [problem(api.call("POST", path + "/approve", {"version": 1})),
                   problem(api.call("POST", path + "/reject", {"version": 1, "reject_reason": "確認"}))]
        # 担当の外の契約単価は開いても出ない。履歴の区画を待たずに撮る
        page = open_path(login(new_page, other), f"/sc-08?institution={institution}&product={product}&from=2028-03-01")
        case.step(page, 1)
        case.step(page, 2)
        found = state(institution, product)
        case.expect(page, 1, [a[:2] for a in answers] == [(403, "FORBIDDEN")] * 2 and found[:2] == ["入力", "1"],
                    f"{answers[0][3]}／{answers[1][3]}・行 {found}")


def test_IT_17_P25(setup, new_page):
    manager = shocho(setup)
    jimu(setup)
    institution, product = pair(setup)
    early = setup.contract(institution, product, "2028-03-01", "27000.00")
    setup.contract(institution, product, "2028-04-01", "26000.00")
    api = setup.shocho()
    slow = (f"NEW.institution_code = {q(institution)} AND NEW.product_code = {q(product)} "
            "AND NEW.valid_from = '2028-04-01'")
    with Case("IT-17", "P25") as case:
        page = open_contract(new_page, manager, institution, product, "2028-04-01")
        with trigger("contract_price", slow, body="PERFORM pg_sleep(2)", event="UPDATE"):
            button(page, "承認して当てる").click()
            confirm_dialog(page)
            # ほかのファイルが行を持つための pg_sleep(held)は数えない
            sleeping = ("SELECT count(*) FROM pg_stat_activity WHERE wait_event = 'PgSleep' "
                        "AND application_name NOT LIKE 'e2e-hold-%'")
            wait_until(lambda: scalar(sleeping) > 0)
            status, error, text, whole = problem(api.call("POST", early + "/approve", {"version": 1}))
            page.wait_for_load_state("networkidle")
        message(page, "承認しました。適用開始日から受注に当たります")
        case.step(page, 1)
        later = state(institution, product, "2028-04-01")
        first = state(institution, product)
        case.expect(page, 1, (status, error) == (422, "PRICE_PERIOD_OVERLAP") and later[:1] == ["承認"]
                    and first[:1] == ["入力"], f"{whole}・2028-04-01 {later}・2028-03-01 {first}")


def test_IT_17_P26(setup, new_page):
    manager = shocho(setup)
    jimu(setup)
    institution, product = pair(setup)
    setup.contract(institution, product, "2028-03-01", "27000.00")
    with Case("IT-17", "P26") as case:
        page = open_contract(new_page, manager, institution, product)
        with held(f"SELECT 1 FROM product WHERE product_code = {q(product)} FOR UPDATE"):
            button(page, "承認して当てる").click()
            with page.expect_response(lambda r: r.url.endswith("/approve"), timeout=20000) as info:
                confirm_dialog(page)
            answer = info.value
            error = answer.json().get("code") if answer.status >= 400 else None
            shown, actual = message(page, BUSY, timeout=15000)
            case.step(page, 1)
        found = state(institution, product)
        case.expect(page, 1, (answer.status, error) == (503, "LOCK_TIMEOUT") and shown and found[:1] == ["入力"],
                    f"{answer.status} {error}・画面「{actual}」・行 {found}")


def test_IT_17_P28(setup, new_page):
    manager = shocho(setup)
    jimu(setup)
    institution, product = pair(setup)
    setup.contract(institution, product, "2028-03-01", "27000.00")
    with Case("IT-17", "P28") as case:
        page = open_contract(new_page, manager, institution, product)
        button(page, "承認して当てる").click()
        asked = page.get_by_role("alertdialog", name=re.compile("確認"))
        expect(asked).to_contain_text("この契約単価を承認します。承認した契約単価は直せません。承認しますか")
        case.step(page, 1)
        asked.get_by_role("button", name=re.compile("^いいえ")).click()
        expect(asked).to_have_count(0)
        page.wait_for_load_state("networkidle")
        found = state(institution, product)
        heading = page.get_by_role("heading", level=1).inner_text()
        case.expect(page, 1, heading == "契約単価登録" and button(page, "承認して当てる").is_visible(), f"画面「{heading}」")
        case.expect(page, 2, found[:2] == ["入力", "1"], f"行 {found}")


def test_IT_17_P29(setup, new_page):
    who = shohin(setup)
    product = setup.product()
    with Case("IT-17", "P29") as case:
        page = open_product(new_page, who, product)
        add_price(page, "2028-04-01", "31000.00")
        send_price(page, "いいえ")
        case.step(page, 1)
        part = section(page, "標準単価の履歴")
        kept = [part.get_by_role("textbox", name="適用開始日").input_value(),
                part.get_by_role("textbox", name="標準単価").last.input_value()]
        case.expect(page, 1, kept == ["2028-04-01", "31,000.00"] and page.get_by_role("alertdialog").count() == 0,
                    f"入れた値 {kept}")
        found = standards(product)
        case.expect(page, 2, found == ["2028-02-01〜9999-12-31 30000.00"], f"版 {found}")


def test_IT_17_P30(setup, new_page):
    who = shohin(setup)
    product = setup.product()
    with Case("IT-17", "P30") as case:
        page = open_product(new_page, who, product)
        add_price(page, "2028-04-01", "31000.00")
        with no_operation_log(who):
            send_price(page)
            shown, actual = message(page, NOT_RECORDED)
            case.step(page, 1)
        case.expect(page, 1, shown, f"画面「{actual}」")
        found = standards(product)
        case.expect(page, 2, found == ["2028-02-01〜9999-12-31 30000.00"], f"版 {found}")
