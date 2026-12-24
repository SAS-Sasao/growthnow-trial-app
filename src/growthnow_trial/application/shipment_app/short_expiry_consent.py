"""90 日未満の了承の登録と取り下げ(MD-14 RecordShortExpiryConsent。API-047。FN-016)。"""
from __future__ import annotations

from ...domain.audit import CREATE, UPDATE
from ..common import Actor, BusinessError, ConcurrencyConflict, business_date, invalid
from ..master_app.party_common import PartyCase, first_registration_race

FUNCTION = "FN-016"


class RecordShortExpiryConsent(PartyCase):
    """医療機関の版は変えない。版は了承の行の版(DC-179)。"""

    def record(self, institution_code: str, version: int | None, values: dict, *, actor_id: str,
               client_address: str | None) -> dict:
        if values["consented_on"] > business_date(self.clock()):
            raise invalid("consented_on", "今日以前の日を入れてください")
        actor = Actor(actor_id, FUNCTION)
        row = {**values, "registered_by": actor_id}
        with first_registration_race(), self.uow_factory() as uow:
            if uow.institutions.get(institution_code) is None:
                raise BusinessError("MASTER_NOT_FOUND")
            current = uow.institutions.consent(institution_code)
            if (current["version"] if current else None) != version:
                raise ConcurrencyConflict()
            if current is None:
                uow.institutions.insert_consent({**row, "institution_code": institution_code}, actor)
                new_version, operation = 1, CREATE
            else:
                new_version = uow.institutions.update_consent(institution_code, row, version, actor)
                operation = UPDATE
            self._record(uow, (actor_id, client_address), operation, FUNCTION, "short_expiry_consent",
                         institution_code, "了承状態、了承日、了承者役職", institution_code)
        return {"consent_status": values["consent_status"], "version": new_version}
