"""医療機関の下の行: 納品先・販売許可・与信限度(API-042〜046)。版は直す行ごとに比べる(DC-179)。"""

from __future__ import annotations

import datetime as dt

from ...domain.master.billing_party import GROUP
from ...domain.master.medical_institution import MedicalInstitution
from ...domain.master.validity_period import ValidityPeriod
from ..audit_app import CREATE, UPDATE
from ..common import Actor, BusinessError, ConcurrencyConflict, business_date, changed_names, changes_detail, invalid
from .party_common import PartyCase, first_registration_race

FUNCTION = "FN-032"
_DESTINATION_LABELS = {
    "destination_name": "納品先名",
    "postal_code": "郵便番号",
    "address": "住所",
    "phone_no": "電話番号",
    "center_code": "出荷物流センター",
    "destination_status": "利用状態",
    "hospital_department_code": "病院部署コード",
}
_LICENSE_LABELS = {"valid_to": "有効期限", "license_no": "許可番号", "verified_on": "確認日"}


class InstitutionParts(PartyCase):
    # ---------------------------------------------------------------- 納品先
    def add_destination(
        self, institution_code: str, values: dict, *, actor_id: str, client_address: str | None
    ) -> dict:
        code = values["destination_code"]
        with self.uow_factory() as uow:
            # 40 の上限と部署コードの重なりは、医療機関の行を取ってから数える(DC-189)
            if uow.institutions.lock(institution_code) is None:
                raise BusinessError("NOT_FOUND")
            if uow.institutions.destination(code) is not None:
                raise BusinessError("DUPLICATE_KEY")
            self._check_department(uow, institution_code, values.get("hospital_department_code"), code)
            if not MedicalInstitution.can_add_destination(uow.institutions.destination_count(institution_code)):
                raise BusinessError("DESTINATION_LIMIT_OVER")
            if not uow.institutions.center_exists(values["center_code"]):
                raise BusinessError("MASTER_NOT_FOUND")
            uow.institutions.insert_destination(
                {**values, "institution_code": institution_code}, Actor(actor_id, FUNCTION)
            )
            self._record(
                uow,
                (actor_id, client_address),
                CREATE,
                FUNCTION,
                "delivery_destination",
                code,
                institution_code=institution_code,
            )
        return {"destination_code": code, "version": 1}

    def change_destination(
        self, code: str, version: int, values: dict, *, actor_id: str, client_address: str | None
    ) -> dict:
        with self.uow_factory() as uow:
            found = uow.institutions.destination(code)
            if found is None:
                raise BusinessError("NOT_FOUND")
            owner = found["institution_code"]
            uow.institutions.lock(owner)
            before = uow.institutions.destination(code)
            if before["version"] != version:
                raise ConcurrencyConflict()
            self._check_department(uow, owner, values.get("hospital_department_code"), code)
            if not uow.institutions.center_exists(values["center_code"]):
                raise BusinessError("MASTER_NOT_FOUND")
            new_version = uow.institutions.update_destination(code, values, version, Actor(actor_id, FUNCTION))
            self._record(
                uow,
                (actor_id, client_address),
                UPDATE,
                FUNCTION,
                "delivery_destination",
                code,
                changed_names(_DESTINATION_LABELS, before, values),
                owner,
            )
        return {"destination_code": code, "version": new_version}

    @staticmethod
    def _check_department(uow, institution_code: str, department: str | None, code: str) -> None:
        if department is not None and uow.institutions.department_taken(institution_code, department, code):
            raise BusinessError("DUPLICATE_KEY")

    # ---------------------------------------------------------------- 販売許可
    def add_license(self, institution_code: str, values: dict, *, actor_id: str, client_address: str | None) -> dict:
        self._check_license_dates(values["valid_from"], values["valid_to"], values["verified_on"])
        key = {
            "institution_code": institution_code,
            "license_type_code": values["license_type_code"],
            "valid_from": values["valid_from"],
        }
        with self.uow_factory() as uow:
            if uow.institutions.get(institution_code) is None or not uow.institutions.license_kind_exists(
                values["license_type_code"]
            ):
                raise BusinessError("MASTER_NOT_FOUND")
            if uow.institutions.license(key) is not None:
                raise BusinessError("DUPLICATE_KEY")
            uow.institutions.insert_license({**values, **key, "verified_by": actor_id}, Actor(actor_id, FUNCTION))
            self._record(
                uow,
                (actor_id, client_address),
                CREATE,
                FUNCTION,
                "sales_license",
                _license_key(key),
                institution_code=institution_code,
            )
        return {"license_type_code": key["license_type_code"], "valid_from": key["valid_from"], "version": 1}

    def change_license(
        self, key: dict, version: int, values: dict, *, actor_id: str, client_address: str | None
    ) -> dict:
        self._check_license_dates(key["valid_from"], values["valid_to"], values["verified_on"])
        with self.uow_factory() as uow:
            before = uow.institutions.license(key)
            if before is None:
                raise BusinessError("NOT_FOUND")
            new_version = uow.institutions.update_license(
                key, {**values, "verified_by": actor_id}, version, Actor(actor_id, FUNCTION)
            )
            # 版の行で履歴を持つので、前後の値を操作内容に残す(DC-195)
            self._record(
                uow,
                (actor_id, client_address),
                UPDATE,
                FUNCTION,
                "sales_license",
                _license_key(key),
                changes_detail(_LICENSE_LABELS, before, values),
                key["institution_code"],
            )
        return {"version": new_version}

    def _check_license_dates(self, valid_from: dt.date, valid_to: dt.date, verified_on: dt.date) -> None:
        try:
            ValidityPeriod(valid_from, valid_to)
        except ValueError:
            raise invalid("valid_to", "有効開始日以後の日を入れてください") from None
        if verified_on > business_date(self.clock()):
            raise invalid("verified_on", "今日以前の日を入れてください")

    # ---------------------------------------------------------------- 与信限度
    def set_credit_limit(
        self, institution_code: str, version: int | None, amount: int, *, actor_id: str, client_address: str | None
    ) -> dict:
        actor = Actor(actor_id, FUNCTION)
        today = business_date(self.clock())
        values = {"credit_limit": amount, "set_on": today, "set_by": actor_id}
        with first_registration_race(), self.uow_factory() as uow:
            institution = uow.institutions.get(institution_code)
            if institution is None:
                raise BusinessError("NOT_FOUND")
            billing = uow.billing_parties.get(institution["billing_code"])
            code = billing["billing_code"]
            current = uow.institutions.credit_limit(code)
            if (current["version"] if current else None) != version:
                raise ConcurrencyConflict()
            if current is None:
                uow.institutions.insert_credit_limit({**values, "billing_code": code}, actor)
                new_version, operation = 1, CREATE
            else:
                new_version = uow.institutions.update_credit_limit(code, values, version, actor)
                operation = UPDATE
            self._record(
                uow,
                (actor_id, client_address),
                operation,
                FUNCTION,
                "credit_limit",
                code,
                "与信限度額",
                institution_code,
            )
        return {
            "billing_code": code,
            "credit_limit": amount,
            "version": new_version,
            "set_on": today,
            "shared": billing["billing_type"] == GROUP,
        }


def _license_key(key: dict) -> str:
    return f"{key['institution_code']}/{key['license_type_code']}/{key['valid_from'].isoformat()}"
