"""利用者と権限の管理(SC-22。API-086〜093)。"""

from __future__ import annotations

import datetime as dt
import uuid

from ...domain import audit
from ...domain.access import User, generate_temporary_password
from ...domain.access.role import CONTACT
from ...domain.access.user import ACTIVE, RETIRED, SUSPENDED, is_no_longer_working
from ..audit_app import RecordOperation
from ..common import (
    Actor,
    BusinessError,
    Clock,
    ConcurrencyConflict,
    DuplicateKey,
    business_date,
    check_result_limit,
    invalid,
)
from .common import run_with_provider
from .ports import AccessUnitOfWorkFactory, IdentityProvider, UserCriteria

FUNCTION = "FN-042"
SEARCH_LIMIT = 1000
LIMIT_MESSAGE = "条件に合う利用者が 1,000 件を超えました。条件を絞ってください"

EMPLOYEE_LABELS = {
    "employee_name": "氏名",
    "office_code": "所属営業所",
    "email": "メールアドレス",
    "employment_status": "在籍状態",
    "retired_on": "退職日",
}
CONTACT_LABELS = {
    "contact_name": "氏名",
    "department_name": "部署名",
    "email": "メールアドレス",
    "invoice_recipient": "請求書受取",
    "contact_status": "担当状態",
}


def target_user(uow, user_id: str) -> User:
    """管理の対象の利用者(行を取る)。無い・バッチ用は NOT_FOUND(DC-189)。"""
    user = uow.users.get(user_id, for_update=True)
    if user is None or user.is_batch:
        raise BusinessError("NOT_FOUND")
    return user


def require_version(user: User, version: int) -> None:
    if user.version != version:
        raise ConcurrencyConflict()


class _EmployeeRegistration:
    """登録(API-088)の、社員の分の検査と行。"""

    institution_code = None

    def __init__(self, data: dict):
        if data.get("contact"):
            raise invalid("contact", "社員には医療機関担当者の項目を入れません")
        if not data.get("employee_no"):
            raise invalid("employee_no", "必須です")
        self.employee_no = data["employee_no"]
        self.fields = data.get("employee") or {}
        self.existing: dict | None = None

    def check(self, uow) -> str | None:
        """検査して、案内の宛先のメールアドレスを返す。"""
        if uow.users.employee_has_user(self.employee_no):
            raise BusinessError("DUPLICATE_KEY")
        self.existing = uow.users.employee(self.employee_no)
        if self.existing is None:
            for field in ("employee_name", "office_code"):
                if not self.fields.get(field):
                    raise invalid(f"employee.{field}", "必須です")
        office_code = self.fields.get("office_code")
        if office_code and not uow.users.office_exists(office_code):
            raise BusinessError("MASTER_NOT_FOUND")
        return self.fields.get("email") or (self.existing or {}).get("email")

    def save(self, uow, actor: Actor, email: str | None) -> dict:
        """社員の行を足すか直し、利用者の行に入れる列を返す。"""
        if self.existing is None:
            uow.users.insert_employee(
                {
                    "employee_no": self.employee_no,
                    "employee_name": self.fields["employee_name"],
                    "office_code": self.fields["office_code"],
                    "email": self.fields.get("email"),
                    "employment_status": "在籍",
                },
                actor,
            )
        else:
            changes = {
                k: v
                for k, v in self.fields.items()
                if k in ("employee_name", "office_code", "email") and v and v != self.existing[k]
            }
            if changes:
                uow.users.update_employee(self.employee_no, changes, actor)
        return {"employee_no": self.employee_no, "contact_no": None}


class _ContactRegistration:
    """登録(API-088)の、医療機関担当者の分の検査と行。"""

    def __init__(self, data: dict):
        if data.get("employee") or data.get("employee_no"):
            raise invalid("employee", "医療機関担当者には社員の項目を入れません")
        self.fields = data.get("contact") or {}
        if not self.fields:
            raise invalid("contact", "必須です")
        self.institution_code = self.fields["institution_code"]

    def check(self, uow) -> str | None:
        if not uow.users.institution_exists(self.institution_code):
            raise BusinessError("MASTER_NOT_FOUND")
        return self.fields.get("email")

    def save(self, uow, actor: Actor, email: str | None) -> dict:
        contact_no = uow.users.next_contact_no()
        uow.users.insert_contact(
            {
                "contact_no": contact_no,
                "institution_code": self.institution_code,
                "contact_name": self.fields["contact_name"],
                "department_name": self.fields.get("department_name"),
                "email": email,
                "invoice_recipient": bool(self.fields.get("invoice_recipient")),
                "contact_status": "担当中",
            },
            actor,
        )
        return {"employee_no": None, "contact_no": contact_no}


def _sent_changes(sent: dict, labels: dict, profile: dict) -> dict:
    """送られた項目のうち、値の変わるもの。送らない(None)は変えず、空文字は空にする。"""
    values = {k: (None if v == "" else v) for k, v in sent.items() if k in labels and v is not None}
    return {k: v for k, v in values.items() if v != profile.get(k)}


def _employee_changes(uow, sent: dict, profile: dict) -> tuple[dict, bool]:
    """(社員の行の変更, 利用を止めるか)。"""
    changes = _sent_changes(sent, EMPLOYEE_LABELS, profile)
    merged = {**profile, **changes}
    stops = is_no_longer_working(merged)
    declared_retired = sent.get("employment_status") == RETIRED or "retired_on" in changes
    if stops and declared_retired and not merged.get("retired_on"):
        raise invalid("employee.retired_on", "退職のときは退職日が必須です")
    if not stops:
        if sent.get("retired_on"):
            raise invalid("employee.retired_on", "在籍のときは退職日を入れません")
        if profile.get("retired_on"):
            changes["retired_on"] = None
    if "office_code" in changes and not uow.users.office_exists(changes["office_code"]):
        raise BusinessError("MASTER_NOT_FOUND")
    return changes, stops


def _contact_changes(sent: dict, profile: dict) -> tuple[dict, bool]:
    """(医療機関担当者の行の変更, 利用を止めるか)。担当外は請求書受取を いいえ にする。"""
    changes = _sent_changes(sent, CONTACT_LABELS, profile)
    merged = {**profile, **changes}
    stops = is_no_longer_working(merged)
    if stops and merged.get("invoice_recipient"):
        changes["invoice_recipient"] = False
    elif stops:
        changes.pop("invoice_recipient", None)
    return changes, stops


class ManageUsersAndRoles:
    def __init__(
        self,
        uow_factory: AccessUnitOfWorkFactory,
        provider: IdentityProvider,
        clock: Clock,
        *,
        employee_password_managed: bool,
    ):
        self.uow_factory = uow_factory
        self.provider = provider
        self.clock = clock
        self.employee_password_managed = employee_password_managed  # 本番の社内の利用者はアカウントを作らない

    def _record(self, uow, actor_id, client_address, operation_type, target_key, detail=None, institution_code=None):
        RecordOperation(uow.operation_logs, self.clock).record(
            user_id=actor_id,
            operation_type=operation_type,
            function_id=FUNCTION,
            target_table="app_user",
            target_key=target_key,
            operation_detail=detail,
            institution_code=institution_code,
            client_address=client_address,
        )

    # ---------------------------------------------------------------- 参照
    def search(
        self, criteria: UserCriteria, *, page: int, size: int, actor_id: str, client_address: str | None
    ) -> tuple[list[dict], int]:
        with self.uow_factory() as uow:
            total = uow.users.count(criteria)
            check_result_limit(total, LIMIT_MESSAGE, limit=SEARCH_LIMIT)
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
            self._record(
                uow, actor_id, client_address, audit.VIEW, user_id, institution_code=profile.get("institution_code")
            )
        status = self.provider.status(user.login_id)
        return {"user": user, "profile": profile, "roles": roles, "status": status}

    def roles(self):
        with self.uow_factory() as uow:
            return uow.users.roles()

    # ---------------------------------------------------------------- 登録(API-088)
    def register(self, data: dict, *, actor_id: str, client_address: str | None) -> dict:
        user_type, login_id = data["user_type"], data["login_id"]
        is_contact = user_type == CONTACT
        registration = (_ContactRegistration if is_contact else _EmployeeRegistration)(data)
        role_codes = list(dict.fromkeys(data.get("role_codes") or []))
        if not role_codes:
            raise invalid("role_codes", "1 つ以上選んでください")
        actor = Actor(actor_id, FUNCTION)
        user_id = str(uuid.uuid4())

        def work(uow, ask):
            if uow.users.find_by_login(login_id) is not None:
                raise BusinessError("DUPLICATE_KEY")
            email = registration.check(uow)
            self._check_roles(uow, user_type, role_codes)
            needs_account = is_contact or self.employee_password_managed
            if needs_account and not email:
                raise BusinessError("MAIL_NOT_REGISTERED")

            owner = registration.save(uow, actor, email)
            uow.users.insert_user(
                {
                    "user_id": user_id,
                    "user_type": user_type,
                    **owner,
                    "login_id": login_id,
                    "mfa_required": is_contact,
                    "user_status": ACTIVE,
                },
                actor,
            )
            uow.users.replace_roles(user_id, role_codes, business_date(self.clock()), actor)
            self._record(
                uow,
                actor_id,
                client_address,
                audit.CREATE,
                user_id,
                f"役割 {len(role_codes)} 件",
                registration.institution_code,
            )
            if needs_account:
                ask(
                    self.provider.create_account,
                    login_id,
                    email,
                    generate_temporary_password(login_id),
                    user_type=user_type,
                    undo=lambda: self.provider.delete_account(login_id),
                    undo_on_commit=True,
                )
            result = {"user_id": user_id, "version": 1}
            if owner["contact_no"]:
                result["contact_no"] = owner["contact_no"]
            return result

        try:
            return run_with_provider(self.uow_factory, work)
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
            if user.is_contact:
                labels = CONTACT_LABELS
                changes, stops = _contact_changes(contact or {}, profile)
            else:
                labels = EMPLOYEE_LABELS
                changes, stops = _employee_changes(uow, employee or {}, profile)
            suspend = stops and not user.is_suspended

            values = {"login_id": login_id}
            if suspend:
                values.update(user_status=SUSPENDED, suspended_on=business_date(self.clock()))
            version = uow.users.update_user(user_id, values, user.version, actor)
            if changes and user.is_contact:
                uow.users.update_contact(user.contact_no, changes, actor)
            elif changes:
                uow.users.update_employee(user.employee_no, changes, actor)
            changed = ["ログイン ID"] if login_id != user.login_id else []
            changed += [labels[k] for k in labels if k in changes]
            if suspend:
                changed.append("利用状態")
            self._record(
                uow,
                actor_id,
                client_address,
                audit.UPDATE,
                user_id,
                "、".join(changed),
                profile.get("institution_code"),
            )
            if suspend or "office_code" in changes:
                uow.sessions.delete_for_user(user_id)
            self._tell_provider(ask, user.login_id, login_id, suspend, changes, profile.get("email"))
            return {"user_id": user_id, "version": version}

        try:
            return run_with_provider(self.uow_factory, work)
        except DuplicateKey:
            raise BusinessError("DUPLICATE_KEY") from None

    def _tell_provider(
        self, ask, old_login_id: str, login_id: str, suspend: bool, changes: dict, old_email: str | None
    ) -> None:
        """後の依頼の失敗で戻せる依頼を先に、知らせのメールを送るメールアドレスの変更を最後に頼む。"""
        provider = self.provider
        if login_id != old_login_id:
            ask(
                provider.change_login_id,
                old_login_id,
                login_id,
                undo=lambda: provider.change_login_id(login_id, old_login_id),
            )
        if suspend:
            ask(provider.disable_account, login_id, undo=lambda: provider.enable_account(login_id))
        if "email" in changes:
            ask(provider.change_email, login_id, changes["email"] or "", old_email=old_email)

    # ---------------------------------------------------------------- 役割(API-090)
    def assign_roles(
        self, user_id: str, version: int, role_codes: list[str], *, actor_id: str, client_address: str | None
    ) -> dict:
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
    def suspend(
        self, user_id: str, version: int, suspended_on: dt.date, *, actor_id: str, client_address: str | None
    ) -> dict:
        actor = Actor(actor_id, FUNCTION)

        def work(uow, ask):
            user = target_user(uow, user_id)
            require_version(user, version)
            if user.is_suspended:
                return {"user_status": user.user_status, "version": user.version}
            new_version = uow.users.update_user(
                user_id, {"user_status": SUSPENDED, "suspended_on": suspended_on}, user.version, actor
            )
            self._record(uow, actor_id, client_address, audit.UPDATE, user_id, "利用状態、停止日")
            uow.sessions.delete_for_user(user_id)
            ask(self.provider.disable_account, user.login_id, undo=lambda: self.provider.enable_account(user.login_id))
            return {"user_status": SUSPENDED, "version": new_version}

        return run_with_provider(self.uow_factory, work)

    def resume(self, user_id: str, version: int, *, actor_id: str, client_address: str | None) -> dict:
        actor = Actor(actor_id, FUNCTION)

        def work(uow, ask):
            user = target_user(uow, user_id)
            require_version(user, version)
            if not user.is_suspended:
                return {"user_status": user.user_status, "version": user.version}
            if is_no_longer_working(uow.users.profile(user)):
                raise invalid("user_status", "退職か担当外の利用者は再開できません")
            new_version = uow.users.update_user(
                user_id, {"user_status": ACTIVE, "suspended_on": None}, user.version, actor
            )
            self._record(uow, actor_id, client_address, audit.UPDATE, user_id, "利用状態、停止日")
            ask(self.provider.enable_account, user.login_id, undo=lambda: self.provider.disable_account(user.login_id))
            return {"user_status": ACTIVE, "version": new_version}

        return run_with_provider(self.uow_factory, work)


__all__ = ["ManageUsersAndRoles", "require_version", "target_user"]
