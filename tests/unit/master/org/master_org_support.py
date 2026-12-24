"""sales/master の org の組（初期データ・暦・発行元・販売許可の期限の知らせ）の補助。src/ の import は関数の中で行う。"""
from __future__ import annotations

import contextlib
import csv
import datetime as dt
import inspect
import pathlib

import support
from support import assert_ok

CALENDAR = "/api/internal/business-calendar"
CENTER_DAYS = "/api/internal/center-operating-days"
ISSUER = "/api/internal/invoice-issuer"
NOTICES = "/api/internal/menu-notices"
INVOICE_NUMBER = "invoice_header.invoice_no"
REJECTED = "INITIAL_DATA_ROW_REJECTED"
REJECTED_MESSAGE = "形に合わない行があるため、このファイルは取り込みませんでした"
LOCKED_MESSAGE = "混み合っています。もう一度操作してください"
ORDER = ["device_category", "license_kind", "sales_office", "distribution_center", "tax_type",
         "number_sequence", "role"]


# ---------------------------------------------------------------- DB の前提
def wipe(db) -> None:
    """全部の表を空にする（基本の行も入れない。初期データ登録の「DB は 0 件」の前提）。"""
    tables = [r["tablename"] for r in db.all("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")]
    db.execute("TRUNCATE " + ", ".join(f'"{t}"' for t in tables) + " RESTART IDENTITY CASCADE")


def add_center(db, code="0001", name="第 1 物流センター", saturday_open=True) -> str:
    db.insert("distribution_center", center_code=code, center_name=name, saturday_open=saturday_open,
              center_status="稼働")
    return code


def add_calendar(db, day, business=False, holiday=None, version=1) -> None:
    db.insert("business_calendar", calendar_date=dt.date.fromisoformat(day), is_business_day=business,
              holiday_name=holiday, version=version)


def add_center_day(db, center, day, operating=True, version=1) -> None:
    db.insert("center_operating_day", center_code=center, calendar_date=dt.date.fromisoformat(day),
              is_operating=operating, version=version)


def calendar_row(db, day):
    return db.one("SELECT * FROM business_calendar WHERE calendar_date = %s", [day])


def center_row(db, day, center="0001"):
    return db.one("SELECT * FROM center_operating_day WHERE center_code = %s AND calendar_date = %s",
                  [center, day])


def add_license_kinds(db) -> None:
    """高度管理の分類と、高度管理を扱える許可種別を 2 つ（L001・L002）。"""
    db.insert("device_category", class_code="3", class_name="高度管理医療機器", class_rank=3,
              license_check_required=True)
    for code, name in (("L001", "高度管理医療機器等販売業"), ("L002", "高度管理医療機器等貸与業")):
        db.insert("license_kind", license_type_code=code, license_type_name=name, max_class_code="3")


def add_license(db, institution, valid_to, kind="L001", valid_from="2021-04-01") -> None:
    db.insert("sales_license", institution_code=institution, license_type_code=kind,
              valid_from=dt.date.fromisoformat(valid_from), valid_to=dt.date.fromisoformat(valid_to),
              license_no=f"架空-{kind}-{valid_to}", verified_on=dt.date.fromisoformat(valid_from),
              verified_by="BATCH")


# ---------------------------------------------------------------- 利用者と呼び出し
def user(env, login_id, role, **kwargs):
    return env.add_user(login_id, [role], user_id=login_id, **kwargs)


def get_year(api, year, center="0001") -> dict:
    return assert_ok(api.get(CALENDAR, params={"year": year, "center_code": center}))


def by_date(items) -> dict:
    return {d["calendar_date"]: d for d in items}


def calendar_day(day, business=False, holiday=None, version=None) -> dict:
    item = {"calendar_date": day, "is_business_day": business, "holiday_name": holiday}
    if version is not None:
        item["version"] = version
    return item


def center_day(day, operating=True, version=None) -> dict:
    item = {"calendar_date": day, "is_operating": operating}
    if version is not None:
        item["version"] = version
    return item


def operation_logs(db) -> list[dict]:
    """ログインを除く操作記録。"""
    return [r for r in db.logs() if r["operation_type"] != "ログイン"]


def history(db, table) -> list[dict]:
    return db.all(f"SELECT * FROM {table}_history ORDER BY history_no")


def issuer_body(**changes) -> dict:
    body = {"issuer_name": "架空メディカル", "postal_code": "000-0000", "address": "架空県架空市 1 丁目",
            "phone_no": "00-0000-0000", "registration_no": "T1234567890123", "bank_name": "架空銀行",
            "bank_branch_name": "架空支店", "deposit_type": "普通", "account_no": "1234567",
            "account_holder": "カクウメディカル", "payment_due_months": 1}
    body.update(changes)
    return body


def add_issuer(db, version=1, address="架空県架空市 1 丁目") -> None:
    db.insert("invoice_issuer", setting_no=1, version=version, **issuer_body(address=address))


def issuer_row(db):
    return db.one("SELECT * FROM invoice_issuer")


# ---------------------------------------------------------------- 初期データ登録
HEADERS = {
    "device_category": ["class_code", "class_name", "class_rank", "license_check_required"],
    "license_kind": ["license_type_code", "license_type_name", "max_class_code"],
    "sales_office": ["office_code", "office_name", "office_type", "phone_no"],
    "distribution_center": ["center_code", "center_name", "wms_site_code", "saturday_open", "center_status"],
    "tax_type": ["tax_code", "valid_from", "valid_to", "tax_name", "tax_rate", "accounting_tax_code"],
    "number_sequence": ["number_type", "next_value"],
    "role": ["role_code", "role_name", "user_type", "role_description"],
}


def device_rows() -> list[list]:
    return [["1", "一般医療機器", "1", "false"], ["2", "管理医療機器", "2", "false"],
            ["3", "高度管理医療機器", "3", "true"]]


def license_rows() -> list[list]:
    return [["L001", "高度管理医療機器等販売業", "3"], ["L002", "管理医療機器販売業", "2"]]


def office_rows() -> list[list]:
    return [["S01", "東営業所", "営業所", "00-0000-0001"], ["S02", "西営業所", "営業所", "00-0000-0002"]]


def center_rows() -> list[list]:
    return [["0001", "第 1 物流センター", "W001", "true", "稼働"],
            ["0002", "第 2 物流センター", "", "false", "稼働"]]


def tax_row(code="T010", valid_from="2019-10-01", valid_to="9999-12-31", rate="10.0") -> list:
    return [code, valid_from, valid_to, "課税", rate, ""]


def sequence_rows() -> list[list]:
    return [[INVOICE_NUMBER, "1"], ["order_header.order_no", "1"], ["receipt.receipt_no", "1"],
            ["closing.closing_no", "1"]]


def role_rows() -> list[list]:
    return [[r["role_code"], r["role_name"], r["user_type"], ""] for r in support.role_rows()]


def seven_files() -> dict[str, list[list]]:
    """UT-1345 の 7 本（3・2・2・2・1・4・15 行）。"""
    return {"device_category": device_rows(), "license_kind": license_rows(), "sales_office": office_rows(),
            "distribution_center": center_rows(), "tax_type": [tax_row()], "number_sequence": sequence_rows(),
            "role": role_rows()}


def write_files(env, files: dict[str, list[list]], headers=None) -> pathlib.Path:
    """フォルダを作り直し、{テーブル名}.csv を UTF-8 で書く。headers で見出しを差し替える。"""
    folder = env.dir / "initial"
    folder.mkdir(exist_ok=True)
    for old in folder.iterdir():
        old.unlink()
    for table, rows in files.items():
        with (folder / f"{table}.csv").open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow((headers or {}).get(table) or HEADERS[table])
            writer.writerows(rows)
    return folder


def register(env, files, headers=None):
    """RegisterInitialData.execute を呼ぶ（app.state.initial_data）。"""
    folder = write_files(env, files, headers)
    state = env.app.state
    assert hasattr(state, "initial_data"), "組み立てに RegisterInitialData（app.state.initial_data）が無い"
    return state.initial_data.execute(folder)


def run_job(env, files) -> int:
    """python -m growthnow_trial.jobs BT-16 <フォルダ> と同じ処理。終了コードを返す。"""
    folder = write_files(env, files)
    from growthnow_trial.jobs import run

    assert "files" in inspect.signature(run).parameters, "jobs.run が files（フォルダ）を受けない"
    return run("BT-16", env.settings(), clock=env.clock, files=folder)


def file_results(result) -> dict:
    """ファイルごとの結果を、テーブル名で引けるようにする。"""
    return {pathlib.Path(f.name).stem: f for f in result.files}


def counts(result) -> dict:
    return {table: (f.inserted, f.updated) for table, f in file_results(result).items()}


def rejected(result, table) -> list:
    """ファイルが取り込まれなかったことを確かめ、行ごとの理由を返す。"""
    found = file_results(result)[table]
    assert found.error_code == REJECTED, (found.error_code, found.message)
    assert found.message == REJECTED_MESSAGE
    assert (found.inserted, found.updated) == (0, 0)
    return list(found.rejected)


def job_logs(db, job_id="BT-16") -> list[dict]:
    return db.all("SELECT * FROM job_log WHERE job_id = %s ORDER BY job_run_id", [job_id])


def hold_job_lock(db, job_id="BT-16"):
    """試験の側の接続でジョブのロックを持つ。放す関数を返す。"""
    from growthnow_trial.adapter import persistence

    assert hasattr(persistence, "job_lock_key"), "adapter.persistence に job_lock_key が無い"
    key = persistence.job_lock_key(job_id)
    db.execute("SELECT pg_advisory_lock(%s)", [key])
    return lambda: db.execute("SELECT pg_advisory_unlock(%s)", [key])


@contextlib.contextmanager
def cut_on_insert(db, table, nth):
    """with の間、table の nth 行目の INSERT で例外を起こす（書き込みの途中で DB の接続が切れた代わり）。"""
    db.execute(
        "CREATE OR REPLACE FUNCTION test_cut_insert() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN "
        f"IF (SELECT count(*) FROM {table}) >= {nth - 1} THEN RAISE EXCEPTION 'test: connection lost'; END IF; "
        "RETURN NEW; END $$")
    db.execute(f"CREATE TRIGGER test_cut_insert BEFORE INSERT ON {table} "
               "FOR EACH ROW EXECUTE FUNCTION test_cut_insert()")
    try:
        yield
    finally:
        db.execute("DROP FUNCTION IF EXISTS test_cut_insert() CASCADE")


# ---------------------------------------------------------------- 販売許可の期限の知らせ
def run_notice(env, day: str) -> None:
    """時計を day の 7 時にして BT-10 を 1 回動かし、正常終了を確かめる。"""
    env.clock.set(f"{day}T07:00:00+09:00")
    from growthnow_trial.jobs import run

    assert run("BT-10", env.settings(), clock=env.clock) == 0
    log = job_logs(env.db, "BT-10")[-1]
    assert (log["run_status"], log["trigger_type"]) == ("正常終了", "定時")


def expiring(env, day: str, sales_rep_no=None) -> list:
    """CheckSalesLicense.list_expiring（app.state.check_sales_license）。"""
    return list(env.app.state.check_sales_license.list_expiring(dt.date.fromisoformat(day),
                                                                sales_rep_no=sales_rep_no))


def notice_mails(db) -> list[dict]:
    """知らせのメールの送信待ち。送るキーの形（EN-046）と状態を確かめて返す。"""
    rows = db.all("SELECT * FROM outbound_queue WHERE channel = 'メール' ORDER BY queue_id")
    for row in rows:
        assert row["idempotency_key"] == "メール:" + row["source_key"], row
        assert (row["status"], row["attempt_count"]) == ("待ち", 0), row
    return rows


def assert_mailed_to(db, *user_ids) -> None:
    """送信待ちが宛先ごとに 1 行。宛先は source_key の中の利用者 ID。"""
    keys = [r["source_key"] for r in notice_mails(db)]
    assert len(keys) == len(user_ids), keys
    for user_id in user_ids:
        assert len([k for k in keys if user_id in k]) == 1, keys


def menu_count(env, account) -> int:
    """API-085 の販売許可の期限が近い医療機関の件数。"""
    return assert_ok(env.login(account).get(NOTICES))["expiring_licenses"]
