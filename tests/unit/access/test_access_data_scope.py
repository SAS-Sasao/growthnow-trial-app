"""FN-042 見られる範囲（specs/unit/sales/FN-042.yaml の UT-1475〜1477・1510）。

受注・消費報告・医療機関の検索の処理は後の feature なので、app.state.authorize_request の check が返す
data_scope.institution_codes（None は全部）で試験の DB の行を絞って確かめる。check が例外を上げないことが
「403 にしない」に当たる。
"""
from __future__ import annotations

import datetime as dt

from support import ROOT, add_institution, ts

H1, H2, H3 = "H000000001", "H000000002", "H000000003"


def check(env, user, api_id):
    return env.app.state.authorize_request.check(user.user_id, api_id)


def set_sales_rep(db, institution_code, user):
    db.execute("UPDATE medical_institution SET sales_rep_no = %s WHERE institution_code = %s",
               [user.employee_no, institution_code])


def scoped(db, table, column, scope):
    """data_scope で表の行を絞り、column の値を並べて返す。"""
    codes = scope.data_scope.institution_codes
    rows = db.all(f"SELECT {column}, institution_code FROM {table} ORDER BY {column}")
    return [r[column] for r in rows if codes is None or r["institution_code"] in codes]


def add_orders(db, orders):
    """[(受注番号, 医療機関コード)] の受注ヘッダを入れる。"""
    db.insert("distribution_center", center_code="C001", center_name="架空センター", saturday_open=False,
              center_status="稼働")
    for code in sorted({institution for _, institution in orders}):
        db.insert("delivery_destination", destination_code=f"{code}-01", institution_code=code,
                  destination_name="架空納品先", address="架空県架空市1", center_code="C001",
                  destination_status="利用中")
    for order_no, code in orders:
        db.insert("order_header", order_no=order_no, order_date=dt.date(2027, 10, 1),
                  received_at=ts("2027-10-01T09:00:00+09:00"), channel="電話", order_type="通常",
                  institution_code=code, destination_code=f"{code}-01", is_urgent=False, same_day_shipping=False,
                  received_by="BATCH", total_amount=1000, credit_result="限度内")


def apis_for(*roles):
    """openapi の x-roles に roles のどれかがある API の番号。"""
    import yaml

    spec = yaml.safe_load((ROOT / "specs/design/sales/openapi.yaml").read_text(encoding="utf-8"))
    return sorted(op["x-id"] for path in spec["paths"].values() for op in path.values()
                  if isinstance(op, dict) and set(roles) & set(op.get("x-roles") or []))


def test_UT_1475_営業と営業所長の範囲は広い方(env, db):
    add_institution(db, H3, office="S02")
    user = env.add_user("eigyo01", ["SALES", "BRANCH_MANAGER"], office="S01")
    set_sales_rep(db, H1, user)
    add_orders(db, [("J00000000001", H1), ("J00000000002", H2), ("J00000000003", H3)])
    result = check(env, user, "API-003")
    assert scoped(db, "order_header", "order_no", result) == ["J00000000001", "J00000000002"]
    for api_id in apis_for("SH-01", "BRANCH_MANAGER"):
        check(env, user, api_id)  # 使えないときは BusinessError(FORBIDDEN)


def test_UT_1476_営業所長だけは自分の営業所の受注(env, db):
    add_institution(db, H3, office="S02")
    user = env.add_user("shocho01", ["BRANCH_MANAGER"], office="S01")
    add_orders(db, [("J00000000001", H1), ("J00000000002", H2), ("J00000000003", H3)])
    result = check(env, user, "API-003")
    assert scoped(db, "order_header", "order_no", result) == ["J00000000001", "J00000000002"]


def test_UT_1477_預託営業は担当の医療機関の消費報告(env, db):
    user = env.add_user("yotaku01", ["CONSIGNMENT_SALES"])
    set_sales_rep(db, H1, user)
    for report_no, code in (("C00000000001", H1), ("C00000000002", H2)):
        db.insert("consumption_report_header", report_no=report_no, institution_code=code, report_type="タブレット",
                  reported_at=ts("2027-10-01T09:00:00+09:00"), reported_by="BATCH")
    result = check(env, user, "API-028")
    assert scoped(db, "consumption_report_header", "report_no", result) == ["C00000000001"]


def test_UT_1510_預託営業の医療機関検索は担当だけ(env, db):
    user = env.add_user("yotaku01", ["CONSIGNMENT_SALES"])
    set_sales_rep(db, H1, user)
    result = check(env, user, "API-038")
    assert scoped(db, "medical_institution", "institution_code", result) == [H1]
