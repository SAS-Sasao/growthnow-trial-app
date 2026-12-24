"""レビューの指摘の反映(医療機関・納品先・販売許可・請求先・コード・並び)。前提の行は tests/unit/master/party の補助を使う。"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

ACCESS = pathlib.Path(__file__).resolve().parents[2] / "access"
PARTY = pathlib.Path(__file__).resolve().parents[2] / "master" / "party"
sys.path.insert(0, str(ACCESS))
sys.path.insert(0, str(PARTY))

import master_party_support as s  # noqa: E402

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_party_review", ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)
access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env

H1 = "H000000001"


@pytest.fixture
def party(env):
    return s.Party(env)


def _fields(response):
    assert response.status_code == 400, (response.status_code, response.text)
    assert response.json()["code"] == "VALIDATION_ERROR"
    return [e["field"] for e in response.json()["errors"]]


def _employee(db, number, status):
    db.insert("employee", employee_no=number, employee_name="架空社員", office_code="S01", employment_status=status)


# ---------------------------------------------------------------- 医療機関
@pytest.mark.parametrize("over, field", [
    ({"institution_type": "診療所", "consignment_enabled": True}, "consignment_enabled"),
    ({"trade_status": "取引停止"}, "trade_stopped_on"),
])
def test_預託在庫は病院だけで取引停止は停止日が要る(party, over, field):
    s.add_billing(party.db, "B000000030")
    api = party.api("SALES_ADMIN")
    assert _fields(api.post(s.INST, json=s.inst_body("H000000050", "B000000030", **over))) == [field]
    assert party.db.count("medical_institution", "institution_code = %s", ["H000000050"]) == 0


def test_変更は今の値と重ねた後の値で見る(party):
    s.set_inst(party.db, H1, institution_type="病院", consignment_enabled=True)
    api = party.api("SALES_ADMIN")
    body = s.inst_change(party.db, institution_type="診療所")
    del body["consignment_enabled"]  # 省いた項目は今の値(有)のまま
    assert _fields(api.put(f"{s.INST}/{H1}", json=body)) == ["consignment_enabled"]
    body = s.inst_change(party.db, trade_status="取引停止")
    assert _fields(api.put(f"{s.INST}/{H1}", json=body)) == ["trade_stopped_on"]


def test_古い行の値が原因のときその項目を直せない役割は止めない(party):
    s.set_inst(party.db, H1, institution_type="診療所", consignment_enabled=True, trade_status="取引停止")
    api = party.api("IT_ADMIN")
    s.assert_status(api.put(f"{s.INST}/{H1}", json=s.inst_change(party.db, web_order_enabled=True)))


def test_担当営業は値を変えたときだけ在籍かを見る(party):
    _employee(party.db, "E901", "退職")
    s.add_billing(party.db, "B000000030")
    api = party.api("SALES_ADMIN")
    body = s.inst_body("H000000050", "B000000030", sales_rep_no="E901")
    assert _fields(api.post(s.INST, json=body)) == ["sales_rep_no"]
    change = s.inst_change(party.db, sales_rep_no="E901")
    assert _fields(api.put(f"{s.INST}/{H1}", json=change)) == ["sales_rep_no"]
    missing = api.put(f"{s.INST}/{H1}", json=s.inst_change(party.db, sales_rep_no="E999"))
    assert (missing.status_code, missing.json()["code"]) == (422, "MASTER_NOT_FOUND")
    s.set_inst(party.db, H1, sales_rep_no="E901")  # 担当が後で退職した行
    s.assert_status(api.put(f"{s.INST}/{H1}", json=s.inst_change(party.db, institution_name="架空改称病院")))


def test_販売許可は開始日と同じ日の期限を通し誤りの文は以後(party):
    api = party.api("QA_REGULATORY")
    path = f"{s.INST}/{H1}/licenses"
    s.assert_status(api.post(path, json=s.license_body("2027-04-01", "2027-04-01")), 201)
    response = api.post(path, json=s.license_body("2030-04-01", "2030-03-31"))
    assert _fields(response) == ["valid_to"]
    assert response.json()["errors"][0]["message"] == "有効開始日以後の日を入れてください"


def test_振込名義カナは半角か全角のカナと名義の記号だけ(party):
    api = party.api("ACCOUNTING")
    for n, bad in enumerate(("かくう", "架空", "KAKUU")):
        body = s.bill_body(f"B00000007{n}", payer_name_kana=bad)
        assert _fields(api.post(s.BILL, json=body)) == ["payer_name_kana"], bad
    good = s.bill_body("B000000080", payer_name_kana="ｲ)ｶｸｳﾞ (ホンイン)－.")
    s.assert_status(api.post(s.BILL, json=good), 201)


@pytest.mark.parametrize("over, field", [
    ({"institution_name": "架空\n病院"}, "institution_name"),
    ({"address": "架空県\t架空市"}, "address"),
    ({"institution_name": "架空\x7f病院"}, "institution_name"),
    ({"address": "架空県\u2028架空市"}, "address"),
])
def test_文字の項目は制御文字と改行を受けない(party, over, field):
    s.add_billing(party.db, "B000000030")
    body = s.inst_body("H000000050", "B000000030", **over)
    assert _fields(party.api("SALES_ADMIN").post(s.INST, json=body)) == [field]


@pytest.mark.parametrize("code", ["H/1", "H?1", "H#1", "H 1", "H%1", "..", "Ｈ1"])
def test_URLに使うコードは英数字とハイフンだけ(party, code):
    s.add_billing(party.db, "B000000030")
    admin, keiri = party.api("SALES_ADMIN"), party.api("ACCOUNTING")
    assert _fields(admin.post(s.INST, json=s.inst_body(code, "B000000030"))) == ["institution_code"]
    assert _fields(admin.post(f"{s.INST}/{H1}/destinations", json=s.dest_body(code))) == ["destination_code"]
    assert _fields(keiri.post(s.BILL, json=s.bill_body(code))) == ["billing_code"]


def test_並びの条件は重ねられない(party):
    api = party.api("SALES_ADMIN")
    for sort in ("institution_code,institution_code", "institution_code,-institution_code"):
        assert _fields(api.get(s.INST, params={"sort": sort})) == ["sort"]


def test_複数選択の条件は選べる値の数まで(party):
    api = party.api("SALES_ADMIN")
    s.assert_status(api.get(s.INST, params={"institution_type": "病院,診療所,調剤薬局"}))
    over = {"institution_type": "病院,病院,病院,病院"}
    assert _fields(api.get(s.INST, params=over)) == ["institution_type"]


# ---------------------------------------------------------------- 発行元
@pytest.mark.parametrize("field, value", [("postal_code", "0000000"), ("phone_no", "00(0000)0000")])
def test_発行元の郵便番号と電話番号は形を見る(party, field, value):
    body = {"issuer_name": "架空メディカル", "postal_code": "000-0000", "address": "架空県架空市",
            "phone_no": "00-0000-0000", "registration_no": "T1234567890123", "bank_name": "架空銀行",
            "bank_branch_name": "架空支店", "deposit_type": "普通", "account_no": "1234567",
            "account_holder": "カクウ", "payment_due_months": 1, field: value}
    api = party.api("ACCOUNTING")
    assert _fields(api.put("/api/internal/invoice-issuer", json=body)) == [field]
