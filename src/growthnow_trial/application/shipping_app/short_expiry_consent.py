"""90 日未満の了承の登録と取り下げ(MD-14 RecordShortExpiryConsent。API-047。FN-016)。"""

from __future__ import annotations

from collections.abc import Callable

from ..audit_app import CREATE, UPDATE, record_change
from ..common import Actor, BusinessError, Clock, ConcurrencyConflict, DuplicateKey, business_date, invalid

FUNCTION = "FN-016"


class RecordShortExpiryConsent:
    """医療機関の版は変えない。版は了承の行の版(DC-179)。uow は institutions を持つ。"""

    def __init__(self, uow_factory: Callable, clock: Clock):
        self.uow_factory = uow_factory
        self.clock = clock

    def record(
        self, institution_code: str, version: int | None, values: dict, *, actor_id: str, client_address: str | None
    ) -> dict:
        if values["consented_on"] > business_date(self.clock()):
            raise invalid("consented_on", "今日以前の日を入れてください")
        try:
            return self._save(institution_code, version, values, actor_id, client_address)
        except DuplicateKey:  # 行が無いと読んだ後に、ほかの人が先に登録した
            raise ConcurrencyConflict() from None

    def _save(
        self, institution_code: str, version: int | None, values: dict, actor_id: str, client_address: str | None
    ) -> dict:
        actor = Actor(actor_id, FUNCTION)
        row = {**values, "registered_by": actor_id}
        with self.uow_factory() as uow:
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
            record_change(
                uow,
                self.clock,
                actor_id=actor_id,
                client_address=client_address,
                operation_type=operation,
                function_id=FUNCTION,
                table="short_expiry_consent",
                key=institution_code,
                detail="了承状態、了承日、了承者役職",
                institution_code=institution_code,
            )
        return {"consent_status": values["consent_status"], "version": new_version}
