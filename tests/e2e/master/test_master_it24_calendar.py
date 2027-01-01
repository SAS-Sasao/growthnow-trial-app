"""結合テスト IT-24（営業日カレンダーとセンター稼働日）。

P3（保留受注通知 BT-12）と P10（緊急受注）は後の feature なので結び付けない。P2 はセンター稼働日の保存までを撮り、
期待の行は書かない（受注の当日出荷対象が後の feature）。2029 年と 2028-02-19 の行は各テストの初めに消し、
暦を使うほかのファイルとは exclusive("calendar") で順にする。
"""
from __future__ import annotations

import datetime as dt

import pytest
from playwright.sync_api import expect

from master_e2e import (CONFLICT, NOT_RECORDED, Case, browser, button, choose, common_data, exclusive, field, fill,
                        login, make_user, message, new_api, new_page, no_operation_log, open_path, paper, playwright,
                        press, pressed, problem, psql, q, row, scalar, section, setup, writes)

CALENDAR = "/api/internal/business-calendar"
CENTER = "/api/internal/center-operating-days"
NEW_YEAR = "この年の暦はまだ登録されていません。既定の営業日を出しています。違う日を直して保存してください"


@pytest.fixture(autouse=True)
def calendar_data():
    with exclusive("calendar"):
        common_data()
        psql("DELETE FROM business_calendar WHERE calendar_date BETWEEN '2029-01-01' AND '2029-12-31';\n"
             "DELETE FROM center_operating_day WHERE calendar_date BETWEEN '2029-01-01' AND '2029-12-31' "
             "OR (center_code = 'C01' AND calendar_date = '2028-02-19')")
        yield


def rows_2029():
    return scalar("SELECT count(*) FROM business_calendar WHERE calendar_date BETWEEN '2029-01-01' AND '2029-12-31'")


def day(date):
    return row(f"SELECT is_business_day, coalesce(holiday_name, ''), version FROM business_calendar "
               f"WHERE calendar_date = {q(date)}")


def it_user(setup, key="情シス1"):
    return setup.who(key, "IT_ADMIN", "情シス " + key[-1])


def logistics(setup):
    return setup.who("物流1", "LOGISTICS", "物流 1")


def open_calendar(new_page, who, year=2029):
    """営業日カレンダー登録を開き、year の第 1 物流センター（C01）の暦を出す。"""
    page = login(new_page, who)
    open_path(page, "/sc-35")
    expect(field(page, "物流センター")).not_to_have_value("")
    fill(page, "年", str(year))
    choose(page, "物流センター", value="C01")
    press(page, "暦を出す")
    expect(page.get_by_role("table").first.locator("caption")).to_contain_text(f"{year}年")
    return page


def month(page, number):
    """1 月から、次の月のボタンで number 月まで送る。"""
    for shown in range(2, number + 1):
        button(page, "次の月").click()
        expect(page.get_by_role("group", name="出している月")).to_contain_text(f"{shown} 月")


def set_holiday(page, date_label, name):
    page.get_by_role("checkbox", name=f"{date_label} 営業日", exact=True).uncheck()
    page.get_by_label(f"{date_label} の祝日名", exact=True).fill(name)
    page.get_by_label(f"{date_label} の祝日名", exact=True).scroll_into_view_if_needed()


def save(page):
    press(page, "営業日カレンダーを保存")


def get_year(api, year=2029, center="C01"):
    return api.call("GET", CALENDAR, params={"year": year, "center_code": center})


def test_IT_24_P01(setup, new_page):
    it = it_user(setup)
    with Case("IT-24", "P1") as case:
        page = open_calendar(new_page, it)
        shown, actual = message(page, NEW_YEAR)
        days = get_year(setup.api("情シス1")).json()["days"]
        wrong = [d["calendar_date"] for d in days
                 if d["is_business_day"] != (dt.date.fromisoformat(d["calendar_date"]).weekday() < 5)
                 or not d["is_default"] or d.get("version") is not None]
        case.expect(page, 1, shown and len(days) == 365 and not wrong,
                    f"画面「{actual}」・{len(days)} 日・既定と違う日 {wrong[:5]}")
        set_holiday(page, "2029/1/8", "成人の日")
        before = writes(it)
        save(page)
        shown, actual = message(page, "暦を変更しました")
        case.step(page, 1)
        added = writes(it) - before
        case.expect(page, 2, shown and day("2029-01-08") == ["f", "成人の日", "1"] and added == 1,
                    f"画面「{actual}」・2029-01-08 {day('2029-01-08')}・操作記録 +{added} 行")


def test_IT_24_P02(setup, new_page):
    with Case("IT-24", "P2") as case:
        page = open_calendar(new_page, logistics(setup), 2028)
        month(page, 2)
        box = page.get_by_role("checkbox", name="2028/2/19 稼働", exact=True)
        box.check()
        press(page, "センター稼働日を保存")
        message(page, "暦を変更しました")
        box.scroll_into_view_if_needed()
        case.step(page, 1)
        found = row("SELECT is_operating, version FROM center_operating_day "
                    "WHERE center_code = 'C01' AND calendar_date = '2028-02-19'")
        assert found == ["t", "1"], found


def test_IT_24_P04(setup, new_page):
    logistics(setup)
    it_user(setup)

    def totals():
        return [rows_2029(), scalar("SELECT count(*) FROM center_operating_day WHERE calendar_date = '2028-02-19' "
                                    "AND center_code = 'C01'")]

    with Case("IT-24", "P4") as case:
        first = problem(setup.api("物流1").call("PUT", CALENDAR, {
            "days": [{"calendar_date": "2029-01-08", "is_business_day": False}]}))
        second = problem(setup.api("情シス1").call("PUT", CENTER, {
            "center_code": "C01", "days": [{"calendar_date": "2028-02-19", "is_operating": True}]}))
        page = paper(new_page(), "物流 1 の API-108 と情シス 1 の API-109 の応答", first[3] + "\n\n" + second[3])
        case.step(page, 1)
        case.step(page, 2)
        refused = all(a[:2] == (403, "FORBIDDEN") and a[2].startswith("この操作をする権限がありません")
                      for a in (first, second))
        case.expect(page, 1, refused and totals() == [0, 0],
                    f"{first[0]} {first[1]}「{first[2]}」・{second[0]} {second[1]}「{second[2]}」・行 {totals()}")


def test_IT_24_P05(setup, new_page):
    it = it_user(setup)
    name40 = "あ" * 40
    with Case("IT-24", "P5") as case:
        page = open_calendar(new_page, it)
        set_holiday(page, "2029/1/8", name40)
        save(page)
        shown, actual = message(page, "暦を変更しました")
        case.step(page, 1)
        case.expect(page, 1, shown and day("2029-01-08")[1:2] == [name40],
                    f"画面「{actual}」・保存した行 {day('2029-01-08')}")
        response = setup.api("情シス1").call("PUT", CALENDAR, {"days": [
            {"calendar_date": "2029-01-08", "is_business_day": False, "holiday_name": "あ" * 41, "version": 1}]})
        status, error, text, whole = problem(response)
        page = paper(new_page(), "41 字の API-108 の応答", whole)
        case.step(page, 2)
        kept = day("2029-01-08")
        case.expect(page, 2, (status, error) == (400, "VALIDATION_ERROR") and text.startswith("入力に誤りがあります")
                    and kept[1:] == [name40, "1"], f"{status} {error}「{text}」・版 {kept[2:]}")


def test_IT_24_P06(setup, new_page):
    logistics(setup)

    def total():
        return scalar("SELECT count(*) FROM center_operating_day WHERE center_code = 'C99'")

    with Case("IT-24", "P6") as case:
        status, error, text, whole = problem(setup.api("物流1").call("PUT", CENTER, {
            "center_code": "C99", "days": [{"calendar_date": "2029-01-08", "is_operating": True}]}))
        page = paper(new_page(), "物流 1 の API-109（C99）の応答", whole)
        case.step(page, 1)
        case.expect(page, 1, error == "MASTER_NOT_FOUND" and text.startswith("マスタに無いコードです") and total() == 0,
                    f"{status} {error}「{text}」・行 {total()}")


def test_IT_24_P07(setup, new_page):
    it_user(setup)
    body = {"days": [{"calendar_date": "2029-01-08", "is_business_day": False, "holiday_name": "成人の日"}]}
    with Case("IT-24", "P7") as case:
        api = setup.api("情シス1")
        first, second = api.call("PUT", CALENDAR, body), api.call("PUT", CALENDAR, body)
        status, error, _, whole = problem(second)
        page = paper(new_page(), "版なしの API-108 を 2 回", f"1 回目 {first.status}\n2 回目 {whole}")
        case.step(page, 1)
        kept = day("2029-01-08")
        case.expect(page, 1, first.status in (200, 204) and (status, error) == (409, "VERSION_CONFLICT")
                    and kept[2:] == ["1"], f"1 回目 {first.status}・2 回目 {status} {error}・行 {kept}")


def test_IT_24_P08(setup, new_page):
    first, second = it_user(setup), it_user(setup, "情シス2")
    response = setup.api("情シス1").call("PUT", CALENDAR, {"days": [
        {"calendar_date": date, "is_business_day": False, "holiday_name": "架空の休み"}
        for date in ("2029-01-08", "2029-01-09")]})
    assert response.status in (200, 204), response.text()
    with Case("IT-24", "P8") as case:
        page1, page2 = open_calendar(new_page, first), open_calendar(new_page, second)
        page1.get_by_label("2029/1/8 の祝日名", exact=True).fill("先の担当の変更")
        save(page1)
        message(page1, "暦を変更しました")
        case.step(page1, 1)
        page2.get_by_label("2029/1/9 の祝日名", exact=True).fill("後の担当の変更")
        page2.get_by_label("2029/1/8 の祝日名", exact=True).fill("後の担当の変更")
        status, error = pressed(page2, "営業日カレンダーを保存", "PUT")
        shown, actual = message(page2, CONFLICT)
        case.step(page2, 2)
        case.expect(page2, 1, (status, error) == (409, "VERSION_CONFLICT") and shown,
                    f"{status} {error}・画面「{actual}」")
        kept = [day("2029-01-08"), day("2029-01-09")]
        case.expect(page2, 2, kept == [["f", "先の担当の変更", "2"], ["f", "架空の休み", "1"]],
                    f"01-08 {kept[0]}・01-09 {kept[1]}")


def test_IT_24_P09(setup, new_page):
    it = it_user(setup)
    with Case("IT-24", "P9") as case:
        page = open_calendar(new_page, it)
        set_holiday(page, "2029/1/8", "架空の休み")
        set_holiday(page, "2029/1/9", "架空の休み")
        with no_operation_log(it):
            save(page)
            shown, actual = message(page, NOT_RECORDED)
            case.step(page, 1)
        case.expect(page, 1, shown and rows_2029() == 0, f"画面「{actual}」・2029 年の行 {rows_2029()}")


def test_IT_24_P11(setup, new_page):
    it = it_user(setup)
    response = setup.api("情シス1").call("PUT", CALENDAR, {"days": [
        {"calendar_date": "2029-01-08", "is_business_day": False, "holiday_name": "成人の日"}]})
    assert response.status in (200, 204), response.text()
    with Case("IT-24", "P11") as case:
        page = open_calendar(new_page, it)
        # 画面では営業日に戻して保存すると delete_dates を送る
        page.get_by_role("checkbox", name="2029/1/8 営業日", exact=True).check()
        with page.expect_request(lambda r: r.method == "PUT" and r.url.endswith(CALENDAR)) as info:
            button(page, "営業日カレンダーを保存").click()
        sent = info.value.post_data_json
        message(page, "暦を変更しました")
        page.wait_for_load_state("networkidle")
        line = page.get_by_role("table").first.locator("tbody tr").filter(has_text="2029/1/8")
        line.scroll_into_view_if_needed()
        case.step(page, 1)
        box = page.get_by_role("checkbox", name="2029/1/8 営業日", exact=True)
        found = [d for d in get_year(setup.api("情シス1")).json()["days"] if d["calendar_date"] == "2029-01-08"][0]
        case.expect(page, 1, sent.get("delete_dates") == ["2029-01-08"] and day("2029-01-08") == []
                    and box.is_checked() and "既定" in line.inner_text() and found.get("version") is None,
                    f"送った delete_dates {sent.get('delete_dates')}・行 {day('2029-01-08')}・画面の行「{line.inner_text()}」")


def test_IT_24_P12(setup, new_page):
    it_user(setup)
    with Case("IT-24", "P12") as case:
        status, error, text, whole = problem(get_year(setup.api("情シス1"), center="C99"))
        page = paper(new_page(), "API-107（C99）の応答", whole)
        case.step(page, 1)
        case.expect(page, 1, error == "MASTER_NOT_FOUND" and text.startswith("マスタに無いコードです"),
                    f"{status} {error}「{text}」")


def test_IT_24_P13(setup, new_page):
    it = it_user(setup)
    with Case("IT-24", "P13") as case:
        page = open_calendar(new_page, it)
        set_holiday(page, "2029/1/8", "成人の日")
        with page.expect_request(lambda r: r.method == "PUT" and r.url.endswith(CALENDAR)) as info:
            save(page)
        sent = info.value.post_data_json or {}
        shown, actual = message(page, "暦を変更しました")
        case.step(page, 1)
        case.expect(page, 1, sent.get("year") == 2029 and shown and day("2029-01-08") == ["f", "成人の日", "1"],
                    f"送った年 {sent.get('year')}・画面「{actual}」・2029-01-08 {day('2029-01-08')}")
