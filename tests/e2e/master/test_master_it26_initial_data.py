"""結合テスト IT-26（初期データ登録 BT-16）。画面の無いジョブを api のコンテナで起動する。

DB は共有なので「空の DB」にはせず、回ごとに作るコードの行だけを数える。役割は今の行をそのまま書き戻す。
BT-16 はジョブのロックを持つので、このファイルは exclusive("bt16") で順にする。
"""
from __future__ import annotations

import hashlib
import random
import uuid

import pytest
from playwright.sync_api import expect

from master_e2e import (BUSY, TODAY, Case, browser, code, code_field, choose, exclusive, fill, held, in_api, letters,
                        login, make_user, mark, message, new_api, new_page, open_path, paper, playwright, press,
                        problem, psql, q, row, scalar, section, setup, trigger)

# 表の名前 → (見出し, 主キーの列)
HEADERS = {
    "device_category": "class_code,class_name,class_rank,license_check_required",
    "license_kind": "license_type_code,license_type_name,max_class_code",
    "sales_office": "office_code,office_name,office_type,phone_no",
    "distribution_center": "center_code,center_name,wms_site_code,saturday_open,center_status",
    "tax_type": "tax_code,valid_from,valid_to,tax_name,tax_rate,accounting_tax_code",
    "number_sequence": "number_type,next_value",
    "role": "role_code,role_name,user_type,role_description",
}
FULL = [3, 2, 2, 2, 2, 5, 15]


@pytest.fixture(autouse=True)
def one_at_a_time():
    with exclusive("bt16"):
        yield


class Files:
    """回ごとのコードで作る 7 つのファイルの中身。"""

    def __init__(self):
        tail = letters(2)
        self.classes = [letters(2) for _ in range(3)]
        self.licenses = ["L" + letters(3) for _ in range(2)]
        self.offices = ["E" + letters(3) for _ in range(2)]
        self.centers = ["C" + letters(3) for _ in range(2)]
        self.taxes = ["S" + tail + "0", "S" + tail + "8"]
        run = mark(6)
        self.numbers = [f"e2e26.{run}.{n}" for n in range(1, 6)]
        roles = psql("SELECT role_code, role_name, user_type, coalesce(role_description, '') FROM role "
                     "ORDER BY role_code").split("\n")
        self.tables = {
            "device_category": [[c, f"架空の分類 {c}", str(n + 1), "true"] for n, c in enumerate(self.classes)],
            "license_kind": [[c, f"架空の許可 {c}", self.classes[-1]] for c in self.licenses],
            "sales_office": [[c, f"架空の営業所 {c}", "営業所", "000-000-0000"] for c in self.offices],
            "distribution_center": [[c, f"架空の物流センター {c}", "W" + c, "false", "停止"] for c in self.centers],
            "tax_type": [[c, "2019-10-01", "9999-12-31", f"架空の税区分 {c}", rate, "T" + c]
                         for c, rate in zip(self.taxes, ["10", "8"])],
            "number_sequence": [[n, "1"] for n in self.numbers],
            "role": [line.split("|") for line in roles],
        }

    def keys(self, table):
        return ", ".join(q(value) for value in {"device_category": self.classes, "license_kind": self.licenses,
                                                "sales_office": self.offices, "distribution_center": self.centers,
                                                "tax_type": self.taxes, "number_sequence": self.numbers}[table])

    def counts(self):
        """今回のコードの行数（役割は表の全部）。"""
        found = []
        for table, column in [("device_category", "class_code"), ("license_kind", "license_type_code"),
                              ("sales_office", "office_code"), ("distribution_center", "center_code"),
                              ("tax_type", "tax_code"), ("number_sequence", "number_type")]:
            found.append(scalar(f"SELECT count(*) FROM {table} WHERE {column} IN ({self.keys(table)})"))
        return found + [scalar("SELECT count(*) FROM role")]


def text_of(table, rows):
    return "\n".join([HEADERS[table]] + [",".join(f'"{v}"' if "," in v else v for v in line) for line in rows]) + "\n"


def load(tables):
    """tables（表 → 行）をコンテナの一時のフォルダに置いて BT-16 を起動する。(終了コード, 出力)。"""
    folder = f"/tmp/e2e26-{uuid.uuid4().hex[:8]}"
    rc, output = in_api("mkdir", folder)
    assert rc == 0, output
    for table, rows in tables.items():
        rc, output = in_api("sh", "-c", 'cat > "$1"', "sh", f"{folder}/{table}.csv", stdin=text_of(table, rows))
        assert rc == 0, output
    return in_api("python", "-m", "growthnow_trial.jobs", "BT-16", folder)


def journal():
    return psql("SELECT run_status, result_detail FROM job_log WHERE job_id = 'BT-16' "
                "ORDER BY job_run_id DESC LIMIT 1")


def sheet(new_page, title, rc, output, counts):
    return paper(new_page(), title, f"終了コード {rc}\n出力:\n{output}\n\nジョブ記録: {journal()}\n行数: {counts}")


def test_IT_26_P01(new_page):
    files = Files()
    with Case("IT-26", "P1") as case:
        rc, output = load(files.tables)
        page = sheet(new_page, "初期データ登録（7 つのファイル）", rc, output, files.counts())
        case.step(page, 1)
        case.expect(page, 1, rc == 0 and files.counts() == FULL, f"終了コード {rc}・行数 {files.counts()}")
        noted = journal()
        case.expect(page, 2, noted.startswith("正常終了") and "sales_office.csv: 登録 2 件" in noted,
                    f"ジョブ記録 {noted}")


def test_IT_26_P02(new_page):
    files = Files()
    files.tables["sales_office"][0][0] = ""
    files.offices[0] = files.offices[1]
    with Case("IT-26", "P2") as case:
        rc, output = load(files.tables)
        counts = files.counts()
        page = sheet(new_page, "初期データ登録（営業所の 1 行が誤り）", rc, output, counts)
        case.step(page, 1)
        case.expect(page, 1, counts == [3, 2, 0, 2, 2, 5, 15], f"行数 {counts}")
        noted = journal()
        case.expect(page, 2, noted.startswith("異常終了")
                    and "形に合わない行があるため、このファイルは取り込みませんでした" in noted + output
                    and "sales_office.csv: 1 行目 営業所コード" in noted, f"ジョブ記録 {noted}")


def test_IT_26_P03(new_page):
    files = Files()
    rc, output = load(files.tables)
    assert rc == 0, output
    with Case("IT-26", "P3") as case:
        rc, output = load(files.tables)
        counts = files.counts()
        page = sheet(new_page, "同じ一式の流し直し", rc, output, counts)
        case.step(page, 1)
        case.expect(page, 1, rc == 0 and counts == FULL, f"終了コード {rc}・行数 {counts}")
        first = files.tables["sales_office"][0]
        rc, output = load({"sales_office": [[first[0], first[1], first[2], "000-000-0009"]]})
        found = psql("SELECT office_code || ' ' || phone_no FROM sales_office "
                     f"WHERE office_code IN ({files.keys('sales_office')}) ORDER BY office_code").split("\n")
        page = sheet(new_page, "営業所の 1 行だけの流し直し", rc, output, found)
        case.step(page, 2)
        case.expect(page, 2, rc == 0 and len(found) == 2 and f"{first[0]} 000-000-0009" in found
                    and f"{files.offices[1]} 000-000-0000" in found, f"営業所 {found}")


def test_IT_26_P04(setup, new_page):
    files = Files()
    rc, output = load(files.tables)
    assert rc == 0, output
    tax = files.taxes[0]
    product = setup.product(price=None, tax_code=tax)

    def versions():
        return psql("SELECT valid_from || '〜' || coalesce(valid_to::text, '') || ' ' || tax_rate FROM tax_type "
                    f"WHERE tax_code = {q(tax)} ORDER BY valid_from").split("\n")

    with Case("IT-26", "P4") as case:
        rc, output = load({"tax_type": [[tax, "2019-10-01", "2028-02-29", "架空の税区分", "10", "T1"],
                                        [tax, "2028-03-01", "9999-12-31", "架空の税区分", "12", "T1"]]})
        two = versions()
        used = psql(f"SELECT tax_code FROM product WHERE product_code = {q(product)}")
        page = sheet(new_page, "税区分の版を足すファイル", rc, output, two)
        case.step(page, 1)
        case.expect(page, 1, rc == 0 and len(two) == 2 and used == tax, f"版 {two}・商品の税区分 {used}")
        rc, output = load({"tax_type": [[tax, "2028-01-01", "9999-12-31", "架空の税区分", "11", "T1"]]})
        page = sheet(new_page, "期間の重なる税区分のファイル", rc, output, versions())
        case.step(page, 2)
        noted = journal()
        case.expect(page, 2, rc == 1 and versions() == two and "tax_type.csv: 1 行目" in noted,
                    f"終了コード {rc}・版 {versions()}・ジョブ記録 {noted}")


def test_IT_26_P05(new_page):
    files = Files()
    rc, output = load(files.tables)
    assert rc == 0, output
    number = files.numbers[0]
    psql(f"UPDATE number_sequence SET next_value = 100 WHERE number_type = {q(number)}")

    def value():
        return psql(f"SELECT next_value FROM number_sequence WHERE number_type = {q(number)}")

    with Case("IT-26", "P5") as case:
        rc, output = load({"number_sequence": [[number, "100"]]})
        page = sheet(new_page, "採番の次番号 100", rc, output, value())
        case.step(page, 1)
        case.expect(page, 1, rc == 0 and value() == "100", f"終了コード {rc}・次番号 {value()}")
        rc, output = load({"number_sequence": [[number, "99"]]})
        page = sheet(new_page, "採番の次番号 99", rc, output, value())
        case.step(page, 2)
        case.expect(page, 2, rc == 1 and value() == "100", f"終了コード {rc}・次番号 {value()}")


def test_IT_26_P06(new_page):
    files = Files()
    key = int.from_bytes(hashlib.sha256(b"job:BT-16").digest()[:8], "big", signed=True)
    with Case("IT-26", "P6") as case:
        with held(f"SELECT pg_advisory_lock({key})", 60):
            rc, output = load(files.tables)
        counts = files.counts()
        page = sheet(new_page, "前の回が動いている間の起動", rc, output, counts)
        case.step(page, 1)
        noted = journal()
        case.expect(page, 1, rc == 1 and noted.startswith("見送り") and counts[:6] == [0] * 6 and BUSY in output + noted,
                    f"終了コード {rc}・行数 {counts}・ジョブ記録 {noted}・出力 {output}")


def test_IT_26_P07(new_page):
    files = Files()
    second = sorted(files.centers)[1]
    # ファイルの 2 行目が second になるように並べる
    files.tables["distribution_center"].sort(key=lambda line: line[0])
    with Case("IT-26", "P7") as case:
        with trigger("distribution_center", f"NEW.center_code = {q(second)}"):
            rc, output = load(files.tables)
        counts = files.counts()
        page = sheet(new_page, "物流センターの 2 行目で DB の誤り", rc, output, counts)
        case.step(page, 1)
        noted = journal()
        case.expect(page, 1, rc == 1 and counts[:4] == [3, 2, 2, 0] and noted.startswith("異常終了"),
                    f"終了コード {rc}・行数 {counts}・ジョブ記録 {noted}")
        rc, output = load(files.tables)
        counts = files.counts()
        page = sheet(new_page, "誤りの設定を外して流し直し", rc, output, counts)
        case.step(page, 2)
        case.expect(page, 2, rc == 0 and counts == FULL, f"終了コード {rc}・行数 {counts}")


def test_IT_26_P08(setup, new_page):
    files = Files()
    rc, output = load(files.tables)
    assert rc == 0, output
    office_code, institution, billing = files.offices[0], code("H"), setup.billing()
    setup.jimu()
    clerk = setup.users["営業事務1"]

    def total(value):
        return scalar(f"SELECT count(*) FROM medical_institution WHERE institution_code = {q(value)}")

    with Case("IT-26", "P8") as case:
        page = login(new_page, clerk)
        open_path(page, "/sc-06")
        fill(page, "医療機関コード", institution)
        fill(page, "医療機関名", "テスト病院 E")
        fill(page, "医療機関名カナ", "テストビョウイン")
        choose(page, "医療機関種別", label="病院")
        choose(page, "担当営業所", value=office_code)
        code_field(page, "請求先", billing)
        press(page, "医療機関を登録")
        expect(section(page, "納品先")).to_be_visible()
        case.step(page, 1)
        case.expect(page, 1, total(institution) == 1, f"担当営業所 {office_code} の医療機関 {total(institution)} 件")
        other = code("H")
        status, error, text, whole = problem(setup.api("営業事務1").call("POST", "/api/internal/institutions", {
            "institution_code": other, "institution_name": "テスト病院 F", "institution_name_kana": "テストビョウイン",
            "institution_type": "病院", "billing_code": setup.billing(), "office_code": "Z" + letters(3),
            "closing_day_type": "月末", "trade_status": "取引中"}))
        page = paper(new_page(), "無い営業所の API-040 の応答", whole)
        case.step(page, 2)
        case.expect(page, 2, error == "MASTER_NOT_FOUND" and total(other) == 0,
                    f"{status} {error}「{text}」・行 {total(other)}")


def test_IT_26_P09(new_page):
    files = Files()
    rows = files.tables["role"]

    def roles():
        return psql("SELECT role_code, role_name, user_type FROM role ORDER BY role_code")

    before = roles()
    rows[0] = [rows[0][0], rows[0][1], "取引先", rows[0][3]]
    rows[1] = [rows[1][0], "架空の別の名前", rows[1][2], rows[1][3]]
    with Case("IT-26", "P9") as case:
        rc, output = load(files.tables)
        counts = files.counts()
        page = sheet(new_page, "利用者区分が形に合わない役割のファイル", rc, output, counts)
        case.step(page, 1)
        noted = journal()
        case.expect(page, 1, rc == 1 and roles() == before and counts[:6] == FULL[:6] and noted.startswith("異常終了")
                    and "role.csv: 1 行目 利用者区分" in noted,
                    f"役割が変わらない {roles() == before}・行数 {counts}・ジョブ記録 {noted}")
