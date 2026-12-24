"""price: 契約単価の登録・変更・承認・差し戻し（FN-036・FN-037）。"""
from __future__ import annotations

import datetime as dt

import pytest

from master_price_support import H1, H2, money
from support import assert_error, assert_ok

FROM = "2027-10-01"
OLD = "2027-04-01"
END = dt.date(9999, 12, 31)
LOG_MESSAGE = "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください"


@pytest.fixture
def base(price):
    price.product()
    price.person("営業事務")
    return price


def old_row(price):
    price.contract(OLD, "1200.00", status="承認")


def test_UT_721_承認すると承認者が入り古い行が閉じる(base):
    old_row(base)
    base.contract(FROM, "1100.00")
    assert_ok(base.approve(FROM, 1))
    row = base.contract_row(FROM)
    assert (row["approval_status"], row["version"]) == ("承認", 2)
    assert row["approved_by"] == base.person("所長").user_id
    assert row["approved_at"] is not None
    assert base.contract_row(OLD)["valid_to"] == dt.date(2027, 9, 30)


def test_UT_722_差し戻すと理由が残り古い行は変えない(base):
    old_row(base)
    base.contract(FROM, "1100.00")
    assert_ok(base.reject(FROM, 1, reason="単価の桁の誤り"))
    row = base.contract_row(FROM)
    assert (row["approval_status"], row["reject_reason"], row["version"]) == ("差し戻し", "単価の桁の誤り", 2)
    assert base.contract_row(OLD)["valid_to"] == END


def test_UT_723_差し戻した行を直すと入力に戻る(base):
    base.contract(FROM, "11000.00", status="差し戻し", version=2, reject_reason="架空の理由")
    assert_ok(base.change_contract(FROM, 2, 1100.0))
    row = base.contract_row(FROM)
    assert (row["approval_status"], row["contract_price"], row["version"]) == ("入力", money("1100.00"), 3)


def test_UT_724_営業事務は承認できない(base):
    base.contract(FROM, "1100.00")
    assert_error(base.approve(FROM, 1, who="営業事務"), 403, "FORBIDDEN")
    row = base.contract_row(FROM)
    assert (row["approval_status"], row["version"]) == ("入力", 1)


def test_UT_725_承認した行は承認できない(base):
    base.contract(FROM, "1100.00", status="承認", version=2)
    before = base.contract_row(FROM)
    assert_error(base.approve(FROM, 2), 422, "NOT_PENDING_APPROVAL", "承認待ちではありません")
    row = base.contract_row(FROM)
    assert (row["approved_by"], row["approved_at"]) == (before["approved_by"], before["approved_at"])


def test_UT_726_差し戻した行は差し戻せない(base):
    base.contract(FROM, "1100.00", status="差し戻し", version=2, reject_reason="架空の理由")
    assert_error(base.reject(FROM, 2), 422, "NOT_PENDING_APPROVAL")
    row = base.contract_row(FROM)
    assert (row["approval_status"], row["version"]) == ("差し戻し", 2)


def test_UT_727_同じキーの契約単価は登録しない(base):
    base.contract(FROM, "1100.00")
    assert_error(base.register_contract(FROM, 1100.0), 409, "DUPLICATE_KEY")
    assert base.db.count("contract_price") == 1


def test_UT_728_無い医療機関の契約単価は登録しない(base):
    response = base.register_contract(FROM, 1100.0, institution="H999999999")
    assert_error(response, 422, "MASTER_NOT_FOUND")
    assert base.db.count("contract_price") == 0


def test_UT_729_承認した契約単価は直せない(base):
    base.contract(FROM, "1100.00", status="承認")
    assert_error(base.change_contract(FROM, 1, 1050.0), 422, "PRICE_NOT_EDITABLE",
                 "承認した契約単価は直せません。新しい適用開始日で登録してください")
    assert base.contract_row(FROM)["contract_price"] == money("1100.00")


def test_UT_730_古い版では直せない(base):
    base.contract(FROM, "1100.00", version=3)
    assert_error(base.change_contract(FROM, 2, 1050.0), 409, "VERSION_CONFLICT")
    row = base.contract_row(FROM)
    assert (row["contract_price"], row["version"]) == (money("1100.00"), 3)


def test_UT_731_差し戻しの行は承認できず古い行も閉じない(base):
    old_row(base)
    base.contract(FROM, "1100.00", status="差し戻し", reject_reason="架空の理由")
    assert_error(base.approve(FROM, 1), 422, "NOT_PENDING_APPROVAL")
    assert base.contract_row(FROM)["approval_status"] == "差し戻し"
    assert base.contract_row(OLD)["valid_to"] == END


def test_UT_732_古い版では承認できない(base):
    old_row(base)
    base.contract(FROM, "1100.00", version=2)
    assert_error(base.approve(FROM, 1), 409, "VERSION_CONFLICT")
    assert base.contract_row(FROM)["approval_status"] == "入力"
    assert base.contract_row(OLD)["valid_to"] == END


def test_UT_733_承認した行は差し戻せない(base):
    base.contract(FROM, "1100.00", status="承認")
    assert_error(base.reject(FROM, 1, reason="再確認"), 422, "NOT_PENDING_APPROVAL")
    assert base.contract_row(FROM)["approval_status"] == "承認"


def test_UT_734_古い版では差し戻せない(base):
    base.contract(FROM, "1100.00", version=2)
    assert_error(base.reject(FROM, 1, reason="再確認"), 409, "VERSION_CONFLICT")
    row = base.contract_row(FROM)
    assert (row["approval_status"], row["reject_reason"]) == ("入力", None)


def test_UT_735_負の契約単価は登録しない(base):
    assert_error(base.register_contract(FROM, -0.01), 400, "VALIDATION_ERROR")
    assert base.db.count("contract_price") == 0


def test_UT_736_契約単価001円は入力の状態で登録し入力者を残す(price):
    price.product()
    clerk = price.env.add_user("jimu-u0002", ["SALES_ADMIN"], user_id="U0002")
    api = price.env.login(clerk)
    response = api.post("/api/internal/contract-prices", json={
        "institution_code": H1, "product_code": "P0000000000000000001", "valid_from": FROM,
        "contract_price": 0.01})
    assert_ok(response, 201)
    assert price.db.count("contract_price") == 1
    row = price.contract_row(FROM)
    assert (row["contract_price"], row["approval_status"], row["entered_by"]) == (money("0.01"), "入力", "U0002")


def test_UT_737_終了日が開始日より前の契約単価は登録しない(base):
    response = base.register_contract("2027-11-01", 1100.0, valid_to="2027-10-31")
    assert_error(response, 400, "VALIDATION_ERROR")
    assert base.db.count("contract_price") == 0


def test_UT_738_操作記録を書けなければ承認と古い行の閉じを戻す(base):
    old_row(base)
    base.contract(FROM, "1100.00")
    base.api("所長")
    base.db.break_operation_log()
    assert_error(base.approve(FROM, 1), 500, "OPERATION_LOG_FAILED")
    row = base.contract_row(FROM)
    assert (row["approval_status"], row["version"]) == ("入力", 1)
    assert base.contract_row(OLD)["valid_to"] == END


def test_UT_953_操作記録を書けなければ契約単価の登録を戻す(base):
    base.api("営業事務")
    base.db.break_operation_log()
    response = base.register_contract(FROM, 1150.0, institution=H2)
    assert_error(response, 500, "OPERATION_LOG_FAILED", LOG_MESSAGE)
    assert base.db.count("contract_price", "institution_code = %s", [H2]) == 0


def test_UT_954_操作記録を書けなければ契約単価の変更を戻す(base):
    base.contract(FROM, "1100.00")
    base.api("営業事務")
    base.db.break_operation_log()
    assert_error(base.change_contract(FROM, 1, 1050.0), 500, "OPERATION_LOG_FAILED")
    row = base.contract_row(FROM)
    assert (row["contract_price"], row["approval_status"], row["version"]) == (money("1100.00"), "入力", 1)


def test_UT_955_操作記録を書けなければ差し戻しを戻す(base):
    base.contract(FROM, "1100.00")
    base.api("所長")
    base.db.break_operation_log()
    assert_error(base.reject(FROM, 1, reason="単価の根拠が無い"), 500, "OPERATION_LOG_FAILED")
    row = base.contract_row(FROM)
    assert (row["approval_status"], row["reject_reason"], row["version"]) == ("入力", None, 1)


def test_UT_1084_直した単価の前後の値を操作内容に残す(base):
    base.contract(FROM, "1100.00")
    assert_ok(base.change_contract(FROM, 1, 1050.0))
    row = base.contract_row(FROM)
    assert (row["contract_price"], row["version"]) == (money("1050.00"), 2)
    logs = base.writes()
    assert len(logs) == 1 and logs[0]["operation_type"] == "変更", logs
    detail = (logs[0]["operation_detail"] or "").replace(",", "")
    assert "単価" in detail and "1100.00" in detail and "1050.00" in detail, detail


def test_UT_1430_適用終了日を空で入れた契約単価は終了日が空で返る(base):
    body = assert_ok(base.register_contract(FROM, 1100.0), 201)
    assert body.get("valid_to") in (None, "")
    assert base.contract_row(FROM)["valid_to"] == END
    items = assert_ok(base.search_contracts(institution_code=H1))["items"]
    assert len(items) == 1 and items[0].get("valid_to") in (None, ""), items
