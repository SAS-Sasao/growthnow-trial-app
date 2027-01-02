"""医療機関・納品先・販売許可・与信限度・了承・請求先・コード一覧のリポジトリ。"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import text

from ...application.common import Actor
from .locking import RowLocker
from .query import contains_any, count_rows, like_contains, order_by, page_rows, scope_condition
from .rows import insert_row, update_row

_NEAREST = (
    "LEFT JOIN (SELECT institution_code, min(latest) AS nearest_license_valid_to FROM "
    "(SELECT institution_code, license_type_code, max(valid_to) AS latest FROM sales_license "
    "GROUP BY institution_code, license_type_code) t GROUP BY institution_code) l "
    "ON l.institution_code = i.institution_code "
)
_INSTITUTION_SORTS = {
    **{
        name: f"i.{name}"
        for name in (
            "institution_code",
            "institution_name",
            "institution_type",
            "office_code",
            "sales_rep_no",
            "closing_day_type",
            "trade_status",
        )
    },
    "nearest_license_valid_to": "l.nearest_license_valid_to",
}
_BILLING_SORTS = {name: name for name in ("billing_code", "billing_name", "billing_type")}


class _Repository:
    def __init__(self, session):
        self.session = session

    def _all(self, sql: str, params: dict | None = None) -> list[dict]:
        return [dict(row) for row in self.session.execute(text(sql), params or {}).mappings()]

    def _one(self, sql: str, params: dict) -> dict | None:
        rows = self._all(sql, params)
        return rows[0] if rows else None

    def _scalar(self, sql: str, params: dict):
        return self.session.execute(text(sql), params).scalar()


class SqlInstitutionRepository(_Repository):
    # ---------------------------------------------------------------- 医療機関
    def get(self, code: str) -> dict | None:
        return self._one("SELECT * FROM medical_institution WHERE institution_code = :c", {"c": code})

    def lock(self, code: str) -> dict | None:
        return RowLocker.lock(self.session, "medical_institution", {"institution_code": code})

    def insert(self, values: dict, actor: Actor) -> None:
        insert_row(self.session, "medical_institution", values, actor, ("institution_code",))

    def update(self, code: str, values: dict, version: int, actor: Actor) -> int:
        return update_row(
            self.session, "medical_institution", {"institution_code": code}, values, actor, expected_version=version
        )

    def edi_partner_taken(self, partner_code: str, except_code: str) -> bool:
        return self._scalar(
            "SELECT EXISTS (SELECT 1 FROM medical_institution WHERE edi_partner_code = :p AND institution_code <> :c)",
            {"p": partner_code, "c": except_code},
        )

    def count_of_billing(self, billing_code: str, except_code: str) -> int:
        return self._scalar(
            "SELECT count(*) FROM medical_institution WHERE billing_code = :b AND institution_code <> :c",
            {"b": billing_code, "c": except_code},
        )

    def office_exists(self, code: str) -> bool:
        return self._scalar("SELECT EXISTS (SELECT 1 FROM sales_office WHERE office_code = :c)", {"c": code})

    def employment_status(self, number: str) -> str | None:
        """社員の在籍区分。社員番号が無ければ None。"""
        return self._scalar("SELECT employment_status FROM employee WHERE employee_no = :c", {"c": number})

    def center_exists(self, code: str) -> bool:
        return self._scalar("SELECT EXISTS (SELECT 1 FROM distribution_center WHERE center_code = :c)", {"c": code})

    def license_kind_exists(self, code: str) -> bool:
        return self._scalar("SELECT EXISTS (SELECT 1 FROM license_kind WHERE license_type_code = :c)", {"c": code})

    # ---------------------------------------------------------------- 検索
    def count(self, criteria) -> int:
        where, params = self._conditions(criteria)
        return count_rows(self.session, "medical_institution i", where, params)

    def search(self, criteria, *, limit: int, offset: int) -> list[dict]:
        where, params = self._conditions(criteria)
        return page_rows(
            self.session,
            "SELECT i.institution_code, i.institution_name, i.institution_type, i.office_code, i.sales_rep_no, "
            "i.closing_day_type, i.trade_status, l.nearest_license_valid_to FROM medical_institution i "
            f"{_NEAREST}",
            where=where,
            params=params,
            limit=limit,
            offset=offset,
            order=", ".join(filter(None, (order_by(criteria.sort, _INSTITUTION_SORTS), "i.institution_code"))),
        )

    @staticmethod
    def _conditions(criteria) -> tuple[str, dict]:
        scope, params = scope_condition("i.institution_code", criteria.scope)
        where = [scope]
        for column in (
            "institution_code",
            "office_code",
            "sales_rep_no",
            "trade_status",
            "billing_code",
            "closing_day_type",
            "consignment_enabled",
        ):
            value = getattr(criteria, column)
            if value is not None and value != "":
                where.append(f"i.{column} = :{column}")
                params[column] = value
        if criteria.keyword:
            where.append(contains_any(("i.institution_name", "i.institution_name_kana"), "keyword"))
            params["keyword"] = like_contains(criteria.keyword)
        if criteria.institution_types:
            where.append("i.institution_type = ANY(:types)")
            params["types"] = list(criteria.institution_types)
        # 有効期限の範囲は、許可種別ごとに一番遅い有効期限の許可だけで比べる(DC-192・DC-195)
        having = []
        if criteria.license_from:
            having.append("max(s.valid_to) >= :license_from")
            params["license_from"] = criteria.license_from
        if criteria.license_to:
            having.append("max(s.valid_to) <= :license_to")
            params["license_to"] = criteria.license_to
        if having:
            where.append(
                "EXISTS (SELECT 1 FROM sales_license s WHERE s.institution_code = i.institution_code "
                f"GROUP BY s.license_type_code HAVING {' AND '.join(having)})"
            )
        return " AND ".join(where), params

    # ---------------------------------------------------------------- 納品先
    def destinations(self, code: str) -> list[dict]:
        return self._all(
            "SELECT * FROM delivery_destination WHERE institution_code = :c ORDER BY destination_code", {"c": code}
        )

    def destination(self, code: str) -> dict | None:
        return self._one("SELECT * FROM delivery_destination WHERE destination_code = :c", {"c": code})

    def destination_count(self, institution_code: str) -> int:
        return self._scalar(
            "SELECT count(*) FROM delivery_destination WHERE institution_code = :c", {"c": institution_code}
        )

    def department_taken(self, institution_code: str, department: str, except_code: str) -> bool:
        return self._scalar(
            "SELECT EXISTS (SELECT 1 FROM delivery_destination WHERE institution_code = :i "
            "AND hospital_department_code = :d AND destination_code <> :c)",
            {"i": institution_code, "d": department, "c": except_code},
        )

    def insert_destination(self, values: dict, actor: Actor) -> None:
        insert_row(self.session, "delivery_destination", values, actor, ("destination_code",))

    def update_destination(self, code: str, values: dict, version: int, actor: Actor) -> int:
        return update_row(
            self.session, "delivery_destination", {"destination_code": code}, values, actor, expected_version=version
        )

    # ---------------------------------------------------------------- 販売許可
    def licenses(self, code: str) -> list[dict]:
        return self._all(
            "SELECT * FROM sales_license WHERE institution_code = :c ORDER BY license_type_code, valid_from",
            {"c": code},
        )

    def license(self, key: dict) -> dict | None:
        return self._one(
            "SELECT * FROM sales_license WHERE institution_code = :institution_code "
            "AND license_type_code = :license_type_code AND valid_from = :valid_from",
            key,
        )

    def insert_license(self, values: dict, actor: Actor) -> None:
        insert_row(
            self.session, "sales_license", values, actor, ("institution_code", "license_type_code", "valid_from")
        )

    def update_license(self, key: dict, values: dict, version: int, actor: Actor) -> int:
        return update_row(self.session, "sales_license", key, values, actor, expected_version=version)

    # ---------------------------------------------------------------- 与信限度・了承
    def credit_limit(self, billing_code: str) -> dict | None:
        return self._one("SELECT * FROM credit_limit WHERE billing_code = :c", {"c": billing_code})

    def insert_credit_limit(self, values: dict, actor: Actor) -> None:
        insert_row(self.session, "credit_limit", values, actor, ("billing_code",))

    def update_credit_limit(self, billing_code: str, values: dict, version: int, actor: Actor) -> int:
        return update_row(
            self.session, "credit_limit", {"billing_code": billing_code}, values, actor, expected_version=version
        )

    def consent(self, code: str) -> dict | None:
        return self._one("SELECT * FROM short_expiry_consent WHERE institution_code = :c", {"c": code})

    def insert_consent(self, values: dict, actor: Actor) -> None:
        insert_row(self.session, "short_expiry_consent", values, actor, ("institution_code",))

    def update_consent(self, code: str, values: dict, version: int, actor: Actor) -> int:
        return update_row(
            self.session, "short_expiry_consent", {"institution_code": code}, values, actor, expected_version=version
        )


class SqlBillingPartyRepository(_Repository):
    def get(self, code: str) -> dict | None:
        return self._one("SELECT * FROM billing_party WHERE billing_code = :c", {"c": code})

    def lock(self, code: str) -> dict | None:
        return RowLocker.lock(self.session, "billing_party", {"billing_code": code})

    def insert(self, values: dict, actor: Actor) -> None:
        insert_row(self.session, "billing_party", values, actor, ("billing_code",))

    def update(self, code: str, values: dict, version: int, actor: Actor) -> int:
        return update_row(
            self.session, "billing_party", {"billing_code": code}, values, actor, expected_version=version
        )

    def members(self, code: str) -> list[dict]:
        return self._all(
            "SELECT institution_code, institution_name, closing_day_type FROM medical_institution "
            "WHERE billing_code = :c ORDER BY institution_code",
            {"c": code},
        )

    def lock_members(self, code: str) -> list[dict]:
        return RowLocker.lock_all(
            self.session, "medical_institution", {"billing_code": code}, order_by=("institution_code",)
        )

    def set_member_closing(self, institution_code: str, closing: str, actor: Actor) -> int:
        return update_row(
            self.session,
            "medical_institution",
            {"institution_code": institution_code},
            {"closing_day_type": closing},
            actor,
        )

    def count(self, criteria) -> int:
        where, params = self._conditions(criteria)
        return count_rows(self.session, "billing_party", where, params)

    def search(self, criteria, *, limit: int, offset: int) -> list[dict]:
        where, params = self._conditions(criteria)
        return page_rows(
            self.session,
            "SELECT billing_code, billing_name, billing_type, closing_day_type, payer_name_kana FROM billing_party",
            where=where,
            params=params,
            limit=limit,
            offset=offset,
            order=", ".join(filter(None, (order_by(criteria.sort, _BILLING_SORTS), "billing_code"))),
        )

    @staticmethod
    def _conditions(criteria) -> tuple[str, dict]:
        where, params = ["TRUE"], {}
        for column in ("billing_code", "billing_type"):
            value = getattr(criteria, column)
            if value:
                where.append(f"{column} = :{column}")
                params[column] = value
        if criteria.keyword:
            where.append(contains_any(("billing_name", "payer_name_kana"), "keyword"))
            params["keyword"] = like_contains(criteria.keyword)
        return " AND ".join(where), params


_CODE_SQL = {
    "sales-offices": "SELECT office_code AS code, office_name AS name, TRUE AS active FROM sales_office "
    "ORDER BY office_code",
    "distribution-centers": "SELECT center_code AS code, center_name AS name, center_status = '稼働' AS active "
    "FROM distribution_center ORDER BY center_code",
    "device-classes": "SELECT class_code AS code, class_name AS name, TRUE AS active FROM device_category "
    "ORDER BY class_rank, class_code",
    "license-types": "SELECT license_type_code AS code, license_type_name AS name, TRUE AS active "
    "FROM license_kind ORDER BY license_type_code",
    "tax-categories": "SELECT DISTINCT ON (tax_code) tax_code AS code, tax_name AS name, TRUE AS active, "
    "tax_rate, valid_from FROM tax_type WHERE valid_from <= :today AND valid_to >= :today "
    "ORDER BY tax_code, valid_from DESC",
    "employees": "SELECT e.employee_no AS code, e.employee_name AS name, e.employment_status = '在籍' AS active, "
    "u.user_id FROM employee e LEFT JOIN app_user u ON u.employee_no = e.employee_no "
    "ORDER BY e.employee_no",
}


class SqlCodeRepository(_Repository):
    def list(self, kind: str, today: dt.date) -> list[dict] | None:
        """知らない種類は None。"""
        sql = _CODE_SQL.get(kind)
        if sql is None:
            return None
        return self._all(sql, {"today": today} if ":today" in sql else {})
