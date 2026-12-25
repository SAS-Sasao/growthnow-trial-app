"""master の組 party（医療機関・納品先・販売許可・与信限度・短期限品了承・請求先）のテストの補助。

単体テストとステップ定義の両方で使う。呼び口は API（`.claude/state/tmp/master-interface.md`）。
前提の行は DB に直に入れる（共通カラムは tests/unit/access/support.py の Db.insert が足す）。
"""
from __future__ import annotations

import contextlib
import datetime as dt
import os
import threading

from support import assert_error, body_text  # noqa: F401  (テストから使う)

NOW = "2027-04-05T09:00:00+09:00"
TODAY = dt.date(2027, 4, 5)
INST = "/api/internal/institutions"
DEST = "/api/internal/destinations"
BILL = "/api/internal/billing-parties"
LICENSE_KIND = "L01"  # 高度管理医療機器等販売業
NOT_WRITTEN = "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください"
BUSY = "混み合っています。もう一度操作してください"
STALE = "他の人が先に更新しました"
DUPLICATE = "同じコードがもう登録されています"
FORBIDDEN = "この操作をする権限がありません"
ONE_ONLY = "医療機関ごとの請求先には、医療機関を 1 つだけ結び付けられます"
GROUP = "同じ請求先の医療機関と締め日区分が違います"

DEFAULT_LOGIN = {"SALES_ADMIN": "jimu01", "ACCOUNTING": "keiri01", "QA_REGULATORY": "hinshitsu01",
                 "SALES": "eigyo01", "IT_ADMIN": "joho01"}


def day(text: str) -> dt.date:
    return dt.date.fromisoformat(text)


# ---------------------------------------------------------------- 前提の行
def seed_master(db) -> None:
    """医療機器分類・販売許可種別・物流センターを足し、医療機関ごとの請求先に医療機関が 1 つだけになるようにする。"""
    db.insert("device_category", class_code="01", class_name="高度管理医療機器", class_rank=1,
              license_check_required=True)
    db.insert("license_kind", license_type_code=LICENSE_KIND, license_type_name="高度管理医療機器等販売業",
              max_class_code="01")
    for code, name in (("C01", "架空第一物流センター"), ("C02", "架空第二物流センター")):
        db.insert("distribution_center", center_code=code, center_name=name, saturday_open=False,
                  center_status="稼働")
    add_billing(db, "B000000003", "試験用の別の請求先")
    db.execute("UPDATE medical_institution SET billing_code = 'B000000003' WHERE institution_code = 'H000000002'")
    db.execute("UPDATE medical_institution SET web_order_enabled = false, institution_name_kana = 'カクウ'")


def add_billing(db, code, name="試験用の請求先", billing_type="医療機関ごと", closing=None, version=1, **cols):
    row = {"billing_code": code, "billing_name": name, "billing_type": billing_type, "closing_day_type": closing,
           "postal_code": "000-0000", "address": "架空県架空市1", "version": version}
    row.update(cols)
    db.insert("billing_party", **row)


def add_inst(db, code, name="架空医院", billing=None, **cols):
    """billing を省くと、その医療機関だけの請求先（医療機関ごと）を作る。"""
    if billing is None:
        billing = "Z" + code[-9:]
        add_billing(db, billing)
    row = {"institution_code": code, "institution_name": name, "institution_name_kana": "カクウ",
           "institution_type": "病院", "billing_code": billing, "office_code": "S01", "closing_day_type": "月末",
           "invoice_mail_required": False, "lot_on_invoice": False, "consignment_enabled": False,
           "web_order_enabled": False, "edi_enabled": False, "trade_status": "取引中"}
    row.update(cols)
    db.insert("medical_institution", **row)


def set_inst(db, code, **cols):
    names = ", ".join(f"{k} = %s" for k in cols)
    db.execute(f"UPDATE medical_institution SET {names} WHERE institution_code = %s", [*cols.values(), code])


def group_billing(db, code="B000000010", closing="月末", members=("H000000001",), version=1, member_version=1):
    """法人一括の請求先を作り、members の医療機関を結び付ける（無い医療機関は作る）。"""
    add_billing(db, code, "架空医療法人", "法人一括", closing, version)
    for member in members:
        if db.count("medical_institution", "institution_code = %s", [member]) == 0:
            add_inst(db, member, f"架空分院 {member[-1]}", billing=code, closing_day_type=closing,
                     version=member_version)
        else:
            set_inst(db, member, billing_code=code, closing_day_type=closing, version=member_version)


def add_dest(db, code, institution="H000000001", center="C01", department=None, version=1):
    db.insert("delivery_destination", destination_code=code, institution_code=institution,
              destination_name=f"架空納品先 {code[-2:]}", address="架空県架空市2", center_code=center,
              destination_status="利用中", hospital_department_code=department, version=version)


def add_dests(db, count, institution="H000000001"):
    for n in range(1, count + 1):
        add_dest(db, f"D{n:09d}", institution)


def add_license(db, institution="H000000001", valid_from="2025-04-01", valid_to="2028-03-31", version=1,
                license_no="架空許可-0001", kind=LICENSE_KIND):
    db.insert("sales_license", institution_code=institution, license_type_code=kind, valid_from=day(valid_from),
              valid_to=day(valid_to), license_no=license_no, verified_on=day("2025-04-01"), verified_by="BATCH",
              version=version)


def add_credit(db, billing="B000000001", limit=3000000, version=1):
    db.insert("credit_limit", billing_code=billing, credit_limit=limit, set_on=day("2027-04-01"), set_by="BATCH",
              version=version)


def add_consent(db, institution="H000000001", status="了承", version=1):
    db.insert("short_expiry_consent", institution_code=institution, consent_status=status,
              consented_on=day("2027-03-01"), consenter_title="薬剤部長", registered_by="BATCH", version=version)


# ---------------------------------------------------------------- 行を読む
def inst(db, code="H000000001"):
    return db.one("SELECT * FROM medical_institution WHERE institution_code = %s", [code])


def bill(db, code="B000000001"):
    return db.one("SELECT * FROM billing_party WHERE billing_code = %s", [code])


def dest(db, code="D000000001"):
    return db.one("SELECT * FROM delivery_destination WHERE destination_code = %s", [code])


def licenses(db, institution="H000000001"):
    return db.all("SELECT * FROM sales_license WHERE institution_code = %s ORDER BY license_type_code, valid_from",
                  [institution])


def credit(db, billing="B000000001"):
    return db.one("SELECT * FROM credit_limit WHERE billing_code = %s", [billing])


def consents(db, institution="H000000001"):
    return db.all("SELECT * FROM short_expiry_consent WHERE institution_code = %s", [institution])


def institutions(db):
    return db.all("SELECT * FROM medical_institution ORDER BY institution_code")


# ---------------------------------------------------------------- 要求の本文
_INST_FIELDS = ("institution_name", "institution_name_kana", "institution_type", "billing_code", "office_code",
                "sales_rep_no", "closing_day_type", "invoice_mail_required", "lot_on_invoice", "consignment_enabled",
                "web_order_enabled", "edi_enabled", "edi_partner_code", "postal_code", "address", "phone_no",
                "trade_status")
_DEST_FIELDS = ("destination_name", "postal_code", "address", "phone_no", "center_code", "destination_status",
                "hospital_department_code")
_BILL_FIELDS = ("billing_name", "billing_type", "attention", "postal_code", "address", "phone_no", "invoice_email",
                "payer_name_kana", "closing_day_type")


def _current(row, fields, over):
    body = {k: row[k] for k in fields if row[k] is not None}
    body["version"] = row["version"]
    body.update(over)
    return body


def inst_body(code, billing, **over):
    """API-040 の本文。真偽の項目は送らない（既定の値）。"""
    body = {"institution_code": code, "institution_name": "架空新病院", "institution_name_kana": "カクウシンビョウイン",
            "institution_type": "病院", "billing_code": billing, "office_code": "S01", "closing_day_type": "月末",
            "trade_status": "取引中"}
    body.update(over)
    return body


def inst_change(db, code="H000000001", **over):
    """API-041 の本文。今の行の値に over を重ねる。"""
    return _current(inst(db, code), _INST_FIELDS, over)


def dest_body(code, **over):
    body = {"destination_code": code, "destination_name": "架空新納品先", "address": "架空県架空市3",
            "center_code": "C01", "destination_status": "利用中"}
    body.update(over)
    return body


def dest_change(db, code="D000000001", **over):
    return _current(dest(db, code), _DEST_FIELDS, over)


def bill_body(code, **over):
    body = {"billing_code": code, "billing_name": "架空医療法人", "billing_type": "法人一括",
            "postal_code": "000-0000", "address": "架空県架空市4", "closing_day_type": "月末"}
    body.update(over)
    return body


def bill_change(db, code="B000000001", **over):
    return _current(bill(db, code), _BILL_FIELDS, over)


def license_body(valid_from="2027-04-01", valid_to="2033-03-31", license_no="架空許可-0001", kind=LICENSE_KIND):
    return {"license_type_code": kind, "valid_from": valid_from, "valid_to": valid_to, "license_no": license_no,
            "verified_on": "2027-04-01"}


def license_change_body(version, valid_to):
    return {"version": version, "valid_to": valid_to, "license_no": "架空許可-0001", "verified_on": "2027-04-01"}


def consent_body(status="了承", consented_on="2027-04-01", title="薬剤部長", **over):
    body = {"consent_status": status, "consented_on": consented_on, "consenter_title": title}
    body.update(over)
    return body


def license_path(institution="H000000001", valid_from="2025-04-01", kind=LICENSE_KIND):
    return f"{INST}/{institution}/licenses/{kind}/{valid_from}"


# ---------------------------------------------------------------- 登場人物と応答
class Party:
    def __init__(self, env):
        self.env = env
        self.db = env.db
        env.clock.set(NOW)
        seed_master(env.db)
        self.users: dict[str, object] = {}

    def user(self, role, user_id=None):
        user_id = user_id or DEFAULT_LOGIN[role]
        if user_id not in self.users:
            self.users[user_id] = self.env.add_user(user_id, [role], user_id=user_id)
        return self.users[user_id]

    def api(self, role, user_id=None):
        return self.env.login(self.user(role, user_id))

    def log_mark(self):
        return len(self.db.logs())

    def new_logs(self, mark):
        return self.db.logs()[mark:]


def assert_status(response, status=200):
    assert response.status_code == status, (response.status_code, body_text(response))
    return response.json()


# ---------------------------------------------------------------- 行のロック
@contextlib.contextmanager
def holding(sql, params=None, seconds=6.5):
    """別の接続で行を持つ（sql は SELECT … FOR UPDATE）。seconds の後に離すので、待ちの上限が無い実装でも止まらない。"""
    import psycopg

    conn = psycopg.connect(dbname=os.environ["PGDATABASE"])
    conn.execute(sql, params)
    timer = threading.Timer(seconds, conn.rollback)
    timer.start()
    try:
        yield
    finally:
        timer.cancel()
        timer.join()
        conn.close()


def hold_institution(code="H000000001", seconds=6.5):
    return holding("SELECT 1 FROM medical_institution WHERE institution_code = %s FOR UPDATE", [code], seconds)


def hold_billing(code, seconds=6.5):
    return holding("SELECT 1 FROM billing_party WHERE billing_code = %s FOR UPDATE", [code], seconds)
