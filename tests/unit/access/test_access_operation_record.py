"""FN-043 操作記録を残す（RecordOperation。specs/unit/sales/FN-043.yaml）。

UT-787・790・791 の業務の更新（請求先の登録・医療機関の変更）は後の feature の処理なので、
試験の DB の取引の中で SQL の更新と RecordOperation.record を一緒に呼ぶ。
"""
from __future__ import annotations

import pytest

from support import assert_error, assert_ok, user_path
from audit_support import LOG_FAILED, OCTOBER, URL, auditor, execute, record_operation, transaction
from password_support import errors_logged, hospital, it_admin


def _record_institution_change(env, uow):
    record_operation(env, uow, user_id="BATCH", operation_type="変更", function_id="FN-001",
                     target_table="medical_institution", target_key="H000000001",
                     institution_code="H000000001", operation_detail="締め日区分")


def test_UT_787_記録を書けなければ請求先の登録も戻る(env, db):
    from growthnow_trial.application.common import BusinessError

    db.break_operation_log()
    with pytest.raises(BusinessError) as raised:
        with transaction() as uow:
            execute(uow, "INSERT INTO billing_party (billing_code, billing_name, billing_type, postal_code, "
                         "address, created_by, created_program, updated_by, updated_program) VALUES "
                         "('B000000070', '架空請求先 70', '医療機関ごと', '000-0000', '架空県架空市 70', "
                         "'BATCH', 'TEST', 'BATCH', 'TEST')")
            record_operation(env, uow, user_id="BATCH", operation_type="登録", function_id="FN-001",
                             target_table="billing_party", target_key="B000000070")
    assert raised.value.code == "OPERATION_LOG_FAILED"
    assert raised.value.message == LOG_FAILED
    assert db.count("billing_party", "billing_code = 'B000000070'") == 0
    assert db.count("operation_log") == 0


def test_UT_790_締め日の変更1回は記録1行(env, db):
    with transaction() as uow:
        execute(uow, "UPDATE medical_institution SET closing_day_type = '20日', version = version + 1 "
                     "WHERE institution_code = 'H000000001'")
        _record_institution_change(env, uow)
    logs = db.logs()
    assert [(r["operation_type"], r["target_key"], r["institution_code"]) for r in logs] == [
        ("変更", "H000000001", "H000000001")], logs


def test_UT_791_版の衝突で更新が戻れば記録も0行(env, db):
    from growthnow_trial.application.common import ConcurrencyConflict

    db.execute("UPDATE medical_institution SET version = 4 WHERE institution_code = 'H000000001'")
    before = db.one("SELECT * FROM medical_institution WHERE institution_code = 'H000000001'")
    with pytest.raises(ConcurrencyConflict):
        with transaction() as uow:
            _record_institution_change(env, uow)
            updated = execute(uow, "UPDATE medical_institution SET closing_day_type = '20日', "
                                   "version = version + 1 WHERE institution_code = 'H000000001' AND version = 3")
            assert updated.rowcount == 0
            raise ConcurrencyConflict()
    assert db.one("SELECT * FROM medical_institution WHERE institution_code = 'H000000001'") == before
    assert db.count("operation_log") == 0


def test_UT_1490_権限が無くて止めた操作は拒否の記録1件(env, db):
    api = auditor(env, "keiri01", "ACCOUNTING", user_id="U0004")
    assert_error(api.get(URL, params=OCTOBER), 403, "FORBIDDEN")
    assert [r["user_id"] for r in db.logs(result="拒否")] == ["U0004"]


def test_UT_1491_拒否の記録を書けなくても403でERRORを1件(env, db, caplog):
    api = auditor(env, "keiri01", "ACCOUNTING")
    logs = db.count("operation_log")
    db.break_operation_log()
    caplog.clear()
    assert_error(api.get(URL, params=OCTOBER), 403, "FORBIDDEN")
    assert db.count("operation_log") == logs
    assert len(errors_logged(caplog)) == 1, errors_logged(caplog)


def test_UT_1554_操作内容に氏名やメールの値を入れない(env, db):
    target = hospital(env, name="架空 一郎")
    api = env.login(it_admin(env))
    before = len(db.logs("変更"))
    contact = {"contact_name": "架空 花子", "email": "new@example.test", "department_name": "用度課"}
    assert_ok(api.put(user_path(target.user_id), json={"version": 1, "contact": contact}))
    logs = db.logs("変更")[before:]
    assert len(logs) == 1, logs
    detail = logs[0]["operation_detail"] or ""
    for item in ("氏名", "部署名", "メールアドレス"):
        assert item in detail, detail
    numbers = f"{logs[0]['target_key']} {detail}"
    assert target.user_id in numbers or target.contact_no in numbers, numbers
    for value in contact.values():
        assert value not in str(logs[0]), logs[0]
