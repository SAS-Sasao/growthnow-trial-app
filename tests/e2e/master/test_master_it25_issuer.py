"""結合テスト IT-25（請求書発行元設定）のうち P1〜P3・P6〜P8。

P4・P5 は請求書の発行（後の feature）が要るので結び付けない。発行元設定は 1 行だけの表なので、
このファイルの中で行を消して作り直し、終わりに元の行へ戻す（exclusive("issuer")）。
"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from master_e2e import (CONFLICT, INVALID, NOT_RECORDED, Case, browser, choose, close_window, exclusive, field, fill,
                        login, make_user, message, new_api, new_page, no_operation_log, open_path, paper, playwright, press,
                        pressed, problem, psql, q, row, scalar, setup, writes)

ISSUER = "/api/internal/invoice-issuer"
VALUES = {"issuer_name": "架空卸", "postal_code": "000-0000", "address": "架空県架空市 1-1", "phone_no": "000-000-0000",
          "registration_no": "T1234567890123", "bank_name": "架空銀行", "bank_branch_name": "架空支店",
          "deposit_type": "普通", "account_no": "1234567", "account_holder": "カクウオロシ", "payment_due_months": 1}
FIELDS = {"発行元名": "issuer_name", "郵便番号": "postal_code", "住所": "address", "電話番号": "phone_no",
          "適格請求書登録番号": "registration_no", "振込先銀行名": "bank_name", "振込先支店名": "bank_branch_name",
          "口座番号": "account_no", "口座名義": "account_holder"}


@pytest.fixture(autouse=True)
def issuer_empty():
    """各テストは 0 行から始め、終わりに元の行へ戻す。"""
    with exclusive("issuer"):
        saved = psql("SELECT row_to_json(t) FROM invoice_issuer t")
        psql("DELETE FROM invoice_issuer")
        try:
            yield
        finally:
            psql("DELETE FROM invoice_issuer")
            if saved:
                psql(f"INSERT INTO invoice_issuer SELECT * FROM json_populate_record(NULL::invoice_issuer, {q(saved)})")


def total():
    return scalar("SELECT count(*) FROM invoice_issuer")


def stored():
    return row("SELECT version, address, phone_no FROM invoice_issuer")


def keiri(setup, key="経理1"):
    return setup.who(key, "ACCOUNTING", "経理 " + key[-1])


def open_issuer(new_page, who):
    page = login(new_page, who)
    open_path(page, "/sc-36")
    expect(field(page, "発行元名")).to_be_visible()
    return page


def fill_issuer(page, **changes):
    values = VALUES | changes
    for label, key in FIELDS.items():
        fill(page, label, str(values[key]))
    choose(page, "預金種別", value=values["deposit_type"])
    fill(page, "支払期限月数", str(values["payment_due_months"]))


def registered(setup):
    """経理 1 の API で版 1 を作る。"""
    response = setup.keiri().call("PUT", ISSUER, VALUES)
    assert response.status in (200, 201, 204), response.text()


def test_IT_25_P01(setup, new_page):
    who = keiri(setup)
    with Case("IT-25", "P1") as case:
        page = open_issuer(new_page, who)
        fill_issuer(page)
        before = writes(who)
        press(page, "発行元設定を保存")
        shown, actual = message(page, "発行元設定を変更しました")
        case.step(page, 1)
        case.expect(page, 1, shown, f"画面「{actual}」")
        added = writes(who) - before
        case.expect(page, 2, total() == 1 and stored()[0] == "1" and added == 1,
                    f"発行元設定 {total()} 行（版 {stored()[:1]}）・操作記録 +{added} 行")


def test_IT_25_P02(setup, new_page):
    who = keiri(setup)
    with Case("IT-25", "P2") as case:
        page = open_issuer(new_page, who)
        seen = []
        for number, changes in enumerate([{"registration_no": "T12345"}, {"account_no": "12a4567"}], start=1):
            fill_issuer(page, **changes)
            press(page, "発行元設定を保存")
            shown, actual = message(page, INVALID)
            case.step(page, number)
            seen.append(shown)
            close_window(page)
        api = setup.keiri()
        answers = [problem(api.call("PUT", ISSUER, VALUES | changes))[:2] for changes in
                   ({"registration_no": "T12345"}, {"account_no": "12a4567"}, {"payment_due_months": -1})]
        fill_issuer(page, payment_due_months="-1")
        press(page, "発行元設定を保存")
        shown, actual = message(page, INVALID)
        case.step(page, 3)
        seen.append(shown)
        case.expect(page, 1, answers == [(400, "VALIDATION_ERROR")] * 3 and all(seen) and total() == 0,
                    f"API の応答 {answers}・画面の文が出た {seen}「{actual}」・行 {total()}")


def test_IT_25_P03(setup, new_page):
    setup.jimu()
    with Case("IT-25", "P3") as case:
        api = setup.api("営業事務1")
        first, second = problem(api.call("GET", ISSUER)), problem(api.call("PUT", ISSUER, VALUES))
        page = paper(new_page(), "営業事務 1 の API-110 と API-111 の応答", first[3] + "\n\n" + second[3])
        case.step(page, 1)
        case.expect(page, 1, first[:2] == second[:2] == (403, "FORBIDDEN") and total() == 0,
                    f"{first[0]} {first[1]}・{second[0]} {second[1]}・行 {total()}")


def test_IT_25_P06(setup, new_page):
    with Case("IT-25", "P6") as case:
        api = setup.keiri()
        first, second = api.call("PUT", ISSUER, VALUES), api.call("PUT", ISSUER, VALUES)
        status, error, _, whole = problem(second)
        page = paper(new_page(), "版なしの API-111 を 2 回", f"1 回目 {first.status} {first.text()}\n2 回目 {whole}")
        case.step(page, 1)
        case.expect(page, 1, first.status in (200, 201, 204) and (status, error) == (409, "VERSION_CONFLICT")
                    and total() == 1 and stored()[0] == "1",
                    f"1 回目 {first.status}・2 回目 {status} {error}・行 {total()}・版 {stored()[:1]}")


def test_IT_25_P07(setup, new_page):
    registered(setup)
    second = keiri(setup, "経理2")
    with Case("IT-25", "P7") as case:
        page1, page2 = open_issuer(new_page, setup.users["経理1"]), open_issuer(new_page, second)
        for page in (page1, page2):
            expect(field(page, "住所")).to_have_value(VALUES["address"])
        fill(page1, "住所", "架空県架空市 3-3")
        press(page1, "発行元設定を保存")
        message(page1, "発行元設定を変更しました")
        case.step(page1, 1, "経理1")
        fill(page2, "電話番号", "000-000-0009")
        status, error = pressed(page2, "発行元設定を保存", "PUT")
        shown, actual = message(page2, CONFLICT)
        left = field(page2, "電話番号").input_value()
        case.expect(page2, 1, (status, error) == (409, "VERSION_CONFLICT") and shown
                    and stored() == ["2", "架空県架空市 3-3", "000-000-0000"] and left == "000-000-0009",
                    f"{status} {error}・画面「{actual}」・版/住所/電話 {stored()}・経理 2 の欄 {left}")


def test_IT_25_P08(setup, new_page):
    registered(setup)
    who = setup.users["経理1"]
    with Case("IT-25", "P8") as case:
        page = open_issuer(new_page, who)
        expect(field(page, "住所")).to_have_value(VALUES["address"])
        fill(page, "住所", "架空県架空市 2-2")
        with no_operation_log(who):
            press(page, "発行元設定を保存")
            shown, actual = message(page, NOT_RECORDED)
            case.step(page, 1)
        case.expect(page, 1, shown and stored()[:2] == ["1", VALUES["address"]],
                    f"画面「{actual}」・版と住所 {stored()[:2]}")
