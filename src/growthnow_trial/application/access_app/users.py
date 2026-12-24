"""利用者と権限の管理(SC-22。API-086〜093)。"""
from __future__ import annotations

import datetime as dt
import uuid

from ...domain import audit
from ...domain.access import User, generate_temporary_password
from ...domain.access.role import CONTACT, EMPLOYEE
from ...domain.access.user import ACTIVE, SUSPENDED
from ..audit_app import RecordOperation
from ..common import BusinessError, Clock, ConcurrencyConflict, DuplicateKey, UnitOfWorkFactory, business_date, invalid
from .common import run_with_provider
from .ports import Actor, IdentityProvider, UserCriteria

FUNCTION = "FN-042"
SEARCH_LIMIT = 1000
LIMIT_MESSAGE = "条件に合う利用者が 1,000 件を超えました。条件を絞ってください"
RETIRED = "退職"
NOT_IN_CHARGE = "担当外"

EMPLOYEE_LABELS = {"employee_name": "氏名", "office_code": "所属営業所", "email": "メールアドレス",
                   "employment_status": "在籍状態", "retired_on": "退職日"}
CONTACT_LABELS = {"contact_name": "氏名", "department_name": "部署名", "email": "メールアドレス",
                  "invoice_recipient": "請求書受取", "contact_status": "担当状態"}


def target_user(uow, user_id: str) -> User:
    """管理の対象の利用者(行を取る)。無い・バッチ用は NOT_FOUND(DC-189)。"""
    user = uow.users.get(user_id, for_update=True)
    if user is None or user.is_batch:
        raise BusinessError("NOT_FOUND")
    return user


def require_version(user: User, version: int) -> None:
    if user.version != version:
        raise ConcurrencyConflict()


class ManageUsersAndRoles:
    def __init__(self, uow_factory: UnitOfWorkFactory, provider: IdentityProvider, clock: Clock, *,
                 employee_password_managed: bool):
        self.uow_factory = uow_factory
        self.provider = provider
        self.clock = clock
        self.employee_password_managed = employee_password_managed  # 本番の社内の利用者はアカウントを作らない

    def _record(self, uow, actor_id, client_address, operation_type, target_key, detail=None,
                institution_code=None):
        RecordOperation(uow.operation_logs, self.clock).record(
            user_id=actor_id, operation_type=operation_type, function_id=FUNCTION, target_table="app_user",
            target_key=target_key, operation_detail=detail, institution_code=institution_code,
            client_address=client_address)

    # ---------------------------------------------------------------- 参照
    def search(self, criteria: UserCriteria, *, page: int, size: int, actor_id: str,
               client_address: str | None) -> tuple[list[dict], int]:
        with self.uow_factory() as uow:
            total = uow.users.count(criteria)
            if total > SEARCH_LIMIT:
                raise BusinessError("RESULT_LIMIT_OVER", LIMIT_MESSAGE)
            rows = uow.users.search(criteria, limit=size, offset=(page - 1) * size)
            self._record(uow, actor_id, client_address, audit.VIEW, None, f"利用者の検索 {total} 件")
        for row in rows:
            row["locked"] = bool(self.provider.status(row["login_id"])["locked"])
        return rows, total

    def view(self, user_id: str, *, actor_id: str, client_address: str | None) -> dict:
        with self.uow_factory() as uow:
            user = uow.users.get(user_id)
            if user is None or user.is_batch:
                raise BusinessError("NOT_FOUND")
            profile = uow.users.profile(user)
            roles = uow.users.role_rows(user_id)
            self._record(uow, actor_id, client_address, audit.VIEW, user_id,
                         institution_code=profile.get("institution_code"))
        status = self.provider.status(user.login_id)
        return {"user": user, "profile": profile, "roles": roles, "status": status}

    def roles(self):
        with self.uow_factory() as uow:
            return uow.users.roles()

    # ---------------------------------------------------------------- 登録(API-088)
    def register(self, data: dict, *, actor_id: str, client_address: str | None) -> dict:
        user_type, login_id = data["user_type"], data["login_id"]
        employee = data.get("employee") or {}
        contact = data.get("contact") or {}
        role_codes = list(dict.fromkeys(data.get("role_codes") or []))
        is_contact = user_type == CONTACT
        if is_contact and (employee or data.get("employee_no")):
            raise invalid("employee", "医療機関担当者には社員の項目を入れません")
        if not is_contact and contact:
            raise invalid("contact", "社員には医療機関担当者の項目を入れません")
        if is_contact and not contact:
            raise invalid("contact", "必須です")
        if not is_contact and not data.get("employee_no"):
            raise invalid("employee_no", "必須です")
        if not role_codes:
            raise invalid("role_codes", "1 つ以上選んでください")
        actor = Actor(actor_id, FUNCTION)
        user_id = str(uuid.uuid4())

        def work(uow, ask):
            if uow.users.find_by_login(login_id) is not None:
                raise BusinessError("DUPLICATE_KEY")
            existing = None
            if is_contact:
                if not uow.users.institution_exists(contact["institution_code"]):
                    raise BusinessError("MASTER_NOT_FOUND")
                email = contact.get("email")
            else:
                employee_no = data["employee_no"]
                if uow.users.employee_has_user(employee_no):
                    raise BusinessError("DUPLICATE_KEY")
                existing = uow.users.employee(employee_no)
                if existing is None:
                    for field in ("employee_name", "office_code"):
                        if not employee.get(field):
                            raise invalid(f"employee.{field}", "必須です")
                if employee.get("office_code") and not uow.users.office_exists(employee["office_code"]):
                    raise BusinessError("MASTER_NOT_FOUND")
                email = employee.get("email") or (existing or {}).get("email")
            self._check_roles(uow, user_type, role_codes)
            needs_account = is_contact or self.employee_password_managed
            if needs_account and not email:
                raise BusinessError("MAIL_NOT_REGISTERED")

            contact_no = None
            if is_contact:
                contact_no = uow.users.next_contact_no()
                uow.users.insert_contact({
                    "contact_no": contact_no, "institution_code": contact["institution_code"],
                    "contact_name": contact["contact_name"], "department_name": contact.get("department_name"),
                    "email": email, "invoice_recipient": bool(contact.get("invoice_recipient")),
                    "contact_status": "担当中"}, actor)
            elif existing is None:
                uow.users.insert_employee({
                    "employee_no": data["employee_no"], "employee_name": employee["employee_name"],
                    "office_code": employee["office_code"], "email": employee.get("email"),
                    "employment_status": "在籍"}, actor)
            elif employee:
                changes = {k: v for k, v in employee.items()
                           if k in ("employee_name", "office_code", "email") and v and v != existing[k]}
                if changes:
                    uow.users.update_employee(data["employee_no"], changes, actor)
            uow.users.insert_user({
                "user_id": user_id, "user_type": user_type,
                "employee_no": None if is_contact else data["employee_no"], "contact_no": contact_no,
                "login_id": login_id, "mfa_required": is_contact, "user_status": ACTIVE}, actor)
            uow.users.replace_roles(user_id, role_codes, business_date(self.clock()), actor)
            self._record(uow, actor_id, client_address, audit.CREATE, user_id, f"役割 {len(role_codes)} 件",
                         contact.get("institution_code"))
            if needs_account:
                ask(self.provider.create_account, login_id, email, generate_temporary_password(login_id),
                    user_type=user_type)
            result = {"user_id": user_id, "version": 1}
            if contact_no:
                result["contact_no"] = contact_no
            return result

        try:
            return run_with_provider(self.uow_factory, work,
                                     compensate=lambda: self.provider.delete_account(login_id))
        except DuplicateKey:
            raise BusinessError("DUPLICATE_KEY") from None

    @staticmethod
    def _check_roles(uow, user_type: str, role_codes: list[str]) -> None:
        allowed = {r.role_code for r in uow.users.roles() if r.user_type == user_type}
        if not set(role_codes) <= allowed:
            raise BusinessError("ROLE_NOT_ALLOWED")

    # ---------------------------------------------------------------- 変更(API-089)
    def update(self, user_id: str, data: dict, *, actor_id: str, client_address: str | None) -> dict:
        actor = Actor(actor_id, FUNCTION)
        employee = data.get("employee")
        contact = data.get("contact")

        def work(uow, ask):
            user = target_user(uow, user_id)
            if user.is_contact and employee is not None:
                raise invalid("employee", "医療機関担当者には社員の項目を入れません")
            if not user.is_contact and contact is not None:
                raise invalid("contact", "社員には医療機関担当者の項目を入れません")
            require_version(user, data["version"])
            profile = uow.users.profile(user)
            login_id = data.get("login_id") or user.login_id
            if login_id != user.login_id and uow.users.find_by_login(login_id) is not None:
                raise BusinessError("DUPLICATE_KEY")
            labels = EMPLOYEE_LABELS if not user.is_contact else CONTACT_LABELS
            sent = (contact if user.is_contact else employee) or {}
            changes = {k: v for k, v in sent.items() if k in labels and v is not None and v != profile.get(k)}
            merged = {**profile, **changes}
            if user.is_contact:
                stops = merged.get("contact_status") == NOT_IN_CHARGE
                if stops and merged.get("invoice_recipient"):
                    changes["invoice_recipient"] = False
                elif stops:
                    changes.pop("invoice_recipient", None)
            else:
                stops = merged.get("employment_status") == RETIRED
                if sent.get("employment_status") == RETIRED and not merged.get("retired_on"):
                    raise invalid("employee.retired_on", "退職のときは退職日が必須です")
                if not stops:
                    if sent.get("retired_on"):
                        raise invalid("employee.retired_on", "在籍のときは退職日を入れません")
                    if profile.get("retired_on"):
                        changes["retired_on"] = None
                if "office_code" in changes and not uow.users.office_exists(changes["office_code"]):
                    raise BusinessError("MASTER_NOT_FOUND")
            suspend = stops and not user.is_suspended

            values = {"login_id": login_id}
            if suspend:
                values.update(user_status=SUSPENDED, suspended_on=business_date(self.clock()))
            version = uow.users.update_user(user_id, values, user.version, actor)
            if changes and user.is_contact:
                uow.users.update_contact(user.contact_no, changes, actor)
            elif changes:
                uow.users.update_employee(user.employee_no, changes, actor)
            changed = (["ログイン ID"] if login_id != user.login_id else [])
            changed += [labels[k] for k in labels if k in changes]
            if suspend:
                changed.append("利用状態")
            self._record(uow, actor_id, client_address, audit.UPDATE, user_id, "、".join(changed),
                         profile.get("institution_code"))
            if suspend or "office_code" in changes:
                uow.sessions.delete_for_user(user_id)
            if login_id != user.login_id:
                ask(self.provider.change_login_id, user.login_id, login_id)
            if "email" in changes:
                ask(self.provider.change_email, login_id, changes["email"], old_email=profile.get("email"))
            if suspend:
                ask(self.provider.disable_account, login_id)
            return {"user_id": user_id, "version": version}

        try:
            return run_with_provider(self.uow_factory, work)
        except DuplicateKey:
            raise BusinessError("DUPLICATE_KEY") from None

    # ---------------------------------------------------------------- 役割(API-090)
    def assign_roles(self, user_id: str, version: int, role_codes: list[str], *, actor_id: str,
                     client_address: str | None) -> dict:
        codes = list(dict.fromkeys(role_codes))
        actor = Actor(actor_id, FUNCTION)
        with self.uow_factory() as uow:
            user = target_user(uow, user_id)
            require_version(user, version)
            if not codes:
                raise invalid("role_codes", "1 つ以上選んでください")
            self._check_roles(uow, user.user_type, codes)
            new_version = uow.users.update_user(user_id, {}, user.version, actor)
            uow.users.replace_roles(user_id, codes, business_date(self.clock()), actor)
            self._record(uow, actor_id, client_address, audit.UPDATE, user_id, "役割")
            uow.sessions.delete_for_user(user_id)
        return {"user_id": user_id, "version": new_version}

    # ---------------------------------------------------------------- 停止と再開(API-091・092)
    def suspend(self, user_id: str, version: int, suspended_on: dt.date, *, actor_id: str,
                client_address: str | None) -> dict:
        actor = Actor(actor_id, FUNCTION)

        def work(uow, ask):
            user = target_user(uow, user_id)
            require_version(user, version)
            if user.is_suspended:
                return {"user_status": user.user_status, "version": user.version}
            new_version = uow.users.update_user(
                user_id, {"user_status": SUSPENDED, "suspended_on": suspended_on}, user.version, actor)
            self._record(uow, actor_id, client_address, audit.UPDATE, user_id, "利用状態、停止日")
            uow.sessions.delete_for_user(user_id)
            ask(self.provider.disable_account, user.login_id)
            return {"user_status": SUSPENDED, "version": new_version}

        return run_with_provider(self.uow_factory, work)

    def resume(self, user_id: str, version: int, *, actor_id: str, client_address: str | None) -> dict:
        actor = Actor(actor_id, FUNCTION)

        def work(uow, ask):
            user = target_user(uow, user_id)
            require_version(user, version)
            if not user.is_suspended:
                return {"user_status": user.user_status, "version": user.version}
            profile = uow.users.profile(user)
            if profile.get("employment_status") == RETIRED or profile.get("contact_status") == NOT_IN_CHARGE:
                raise invalid("user_status", "退職か担当外の利用者は再開できません")
            new_version = uow.users.update_user(
                user_id, {"user_status": ACTIVE, "suspended_on": None}, user.version, actor)
            self._record(uow, actor_id, client_address, audit.UPDATE, user_id, "利用状態、停止日")
            ask(self.provider.enable_account, user.login_id)
            return {"user_status": ACTIVE, "version": new_version}

        return run_with_provider(self.uow_factory, work)


__all__ = ["EMPLOYEE", "ManageUsersAndRoles", "require_version", "target_user"]
