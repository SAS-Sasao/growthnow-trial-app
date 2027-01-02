"""自分の情報(API-080・084)とヘルプ(API-112)。"""

from __future__ import annotations

from dataclasses import dataclass

from .ports import AccessUnitOfWorkFactory
from .screens import screens_for

HELP_HOURS = "平日 7〜22 時・土曜 8〜17 時"


@dataclass(frozen=True)
class HelpContact:
    phone_no: str
    email: str
    hours: str = HELP_HOURS


class GetMe:
    def __init__(self, uow_factory: AccessUnitOfWorkFactory):
        self.uow_factory = uow_factory

    def run(self, user_id: str) -> dict:
        with self.uow_factory() as uow:
            user = uow.users.get(user_id)
            profile = uow.users.profile(user)
            roles = uow.users.role_codes(user_id)
        result = {
            "user_id": user.user_id,
            "user_type": user.user_type,
            "display_name": profile.get("contact_name") or profile.get("employee_name"),
            "roles": roles,
            "screens": [s.screen_id for s in screens_for(roles)],
        }
        if user.is_contact:
            result["institution_code"] = profile.get("institution_code")
            result["institution_name"] = profile.get("institution_name")
        return result


class GetHelp:
    def __init__(self, uow_factory: AccessUnitOfWorkFactory, contact: HelpContact):
        self.uow_factory = uow_factory
        self.contact = contact

    def run(self, user_id: str) -> dict:
        with self.uow_factory() as uow:
            roles = uow.users.role_codes(user_id)
        return {
            "contact": {"phone_no": self.contact.phone_no, "email": self.contact.email, "hours": self.contact.hours},
            "screens": [
                {"screen_id": s.screen_id, "screen_name": s.screen_name, "usage": s.usage} for s in screens_for(roles)
            ],
        }
