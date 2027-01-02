"""暦・発行元・期限の知らせ・初期データのリポジトリ(MD-24)。"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import text

from ...application.common import Actor
from ...domain.access_codes import BATCH_USER_ID, SALES_ADMIN
from ...domain.order import ExpiringLicense
from .history import INSERT_OP, HistoryWriter
from .jobs import write_job_end
from .locking import RowLocker
from .query import identifier
from .rows import delete_row, insert_row, update_row


class SqlCalendarRepository:
    def __init__(self, session):
        self.session = session

    def center(self, center_code: str) -> dict | None:
        row = (
            self.session.execute(
                text("SELECT * FROM distribution_center WHERE center_code = :code"), {"code": center_code}
            )
            .mappings()
            .first()
        )
        return dict(row) if row else None

    def business_days(self, first: dt.date, last: dt.date) -> dict[dt.date, dict]:
        rows = self.session.execute(
            text("SELECT * FROM business_calendar WHERE calendar_date BETWEEN :first AND :last"),
            {"first": first, "last": last},
        ).mappings()
        return {row["calendar_date"]: dict(row) for row in rows}

    def center_days(self, center_code: str, first: dt.date, last: dt.date) -> dict[dt.date, dict]:
        rows = self.session.execute(
            text(
                "SELECT * FROM center_operating_day WHERE center_code = :code "
                "AND calendar_date BETWEEN :first AND :last"
            ),
            {"code": center_code, "first": first, "last": last},
        ).mappings()
        return {row["calendar_date"]: dict(row) for row in rows}

    def save_day(self, table: str, key: dict, values: dict, actor: Actor, version: int | None) -> int:
        """版が無ければ新しい行。あれば同じ版の行だけを直す。"""
        if version is None:
            insert_row(self.session, table, {**key, **values}, actor, tuple(key))
            return 1
        return update_row(self.session, table, key, values, actor, expected_version=version)

    def delete_day(self, table: str, key: dict) -> None:
        delete_row(self.session, table, key)


class SqlIssuerRepository:
    _KEY = {"setting_no": 1}

    def __init__(self, session):
        self.session = session

    def get(self) -> dict | None:
        row = (
            self.session.execute(text("SELECT * FROM invoice_issuer WHERE setting_no = :setting_no"), self._KEY)
            .mappings()
            .first()
        )
        return dict(row) if row else None

    def insert(self, values: dict, actor: Actor) -> int:
        insert_row(self.session, "invoice_issuer", {**self._KEY, **values}, actor, tuple(self._KEY))
        return 1

    def update(self, values: dict, actor: Actor, version: int) -> int:
        return update_row(self.session, "invoice_issuer", self._KEY, values, actor, expected_version=version)


class SqlLicenseNoticeRepository:
    def __init__(self, session):
        self.session = session

    def latest_expiring(self, limit: dt.date, sales_rep_no: str | None) -> list[ExpiringLicense]:
        rep = "" if sales_rep_no is None else "WHERE i.sales_rep_no = :rep "
        rows = self.session.execute(
            text(
                "SELECT l.institution_code, l.license_type_code, max(l.valid_to) AS valid_to, i.sales_rep_no "
                "FROM sales_license l JOIN medical_institution i ON i.institution_code = l.institution_code "
                f"{rep}GROUP BY l.institution_code, l.license_type_code, i.sales_rep_no "
                "HAVING max(l.valid_to) <= :limit"
            ),
            {"limit": limit, "rep": sales_rep_no},
        ).mappings()
        return [ExpiringLicense(**row) for row in rows]

    def sales_admin_user_ids(self) -> list[str]:
        """メールを送れる、利用中の営業事務。"""
        return [
            row[0]
            for row in self.session.execute(
                text(
                    "SELECT u.user_id FROM app_user u JOIN user_role r ON r.user_id = u.user_id "
                    "JOIN employee e ON e.employee_no = u.employee_no "
                    "WHERE r.role_code = :role AND u.user_status = '利用中' AND coalesce(e.email, '') <> '' "
                    "ORDER BY u.user_id"
                ),
                {"role": SALES_ADMIN},
            )
        ]

    def user_ids_of_employees(self, employee_nos: set[str]) -> dict[str, str]:
        """社員番号ごとの、メールを送れる利用中の利用者。"""
        rows = self.session.execute(
            text(
                "SELECT e.employee_no, u.user_id FROM app_user u JOIN employee e ON e.employee_no = u.employee_no "
                "WHERE e.employee_no = ANY(:nos) AND u.user_status = '利用中' AND coalesce(e.email, '') <> ''"
            ),
            {"nos": sorted(employee_nos)},
        )
        return {row[0]: row[1] for row in rows}

    def finish_job(self, job_run_id: int, finished_at, status: str, count: int, detail: str) -> None:
        """ジョブ記録の終わりを、送信待ちと同じ取引で書く。"""
        write_job_end(self.session, job_run_id, finished_at, status, count, detail)


class SqlInitialDataRepository:
    def __init__(self, session):
        self.session = session

    def ensure_batch_user(self, actor: Actor) -> None:
        """バッチ用の利用者を 1 行置く。もうあれば何もしない。"""
        inserted = self.session.execute(
            text(
                "INSERT INTO app_user (user_id, user_type, login_id, mfa_required, user_status, "
                "created_by, created_program, updated_by, updated_program) "
                "VALUES (:id, 'バッチ', :id, false, '利用中', :by, :program, :by, :program) "
                "ON CONFLICT (user_id) DO NOTHING RETURNING user_id"
            ),
            {"id": BATCH_USER_ID, "by": actor.user_id, "program": actor.program},
        ).first()
        if inserted:
            HistoryWriter.write(self.session, "app_user", INSERT_OP, {"user_id": BATCH_USER_ID})

    def existing(self, table: str, key: tuple[str, ...], keys: list[tuple]) -> dict[tuple, dict]:
        """今の行をまとめて読む(件数の少ないコードの表なので全部)。採番は対象の行を取ってから読む(DP-04)。"""
        if table == "number_sequence":
            found = (
                RowLocker.lock(self.session, table, {"number_type": number_type})
                for number_type in sorted({k[0] for k in keys})
            )
            rows = [row for row in found if row]
        else:
            rows = self.session.execute(text(f"SELECT * FROM {identifier(table)}")).mappings()
        return {tuple(row[name] for name in key): dict(row) for row in rows}

    def insert(self, table: str, key: tuple[str, ...], values: dict, actor: Actor) -> None:
        insert_row(self.session, table, values, actor, key)

    def update(self, table: str, key: tuple[str, ...], values: dict, actor: Actor) -> None:
        update_row(
            self.session,
            table,
            {name: values[name] for name in key},
            {name: value for name, value in values.items() if name not in key},
            actor,
        )
