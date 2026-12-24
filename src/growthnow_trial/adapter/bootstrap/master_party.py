"""組み立て: 医療機関・請求先・短期限品了承・コード一覧。"""
from __future__ import annotations

from dataclasses import dataclass

from ...application.master_app.billing_parties import MaintainBillingParty
from ...application.master_app.codes import ListCodes
from ...application.master_app.institutions import MaintainMedicalInstitution
from ...application.shipping_app import RecordShortExpiryConsent
from ..persistence.master_party import SqlBillingPartyRepository, SqlCodeRepository, SqlInstitutionRepository
from .shared import Shared


@dataclass(frozen=True)
class PartyCases:
    """ルータに渡すユースケース。"""

    institutions: MaintainMedicalInstitution
    billing_parties: MaintainBillingParty
    consent: RecordShortExpiryConsent
    codes: ListCodes


def compose(shared: Shared) -> PartyCases:
    uow = shared.uow_factory(institutions=SqlInstitutionRepository, billing_parties=SqlBillingPartyRepository,
                             codes=SqlCodeRepository)
    return PartyCases(
        institutions=MaintainMedicalInstitution(uow, shared.clock),
        billing_parties=MaintainBillingParty(uow, shared.clock),
        consent=RecordShortExpiryConsent(uow, shared.clock),
        codes=ListCodes(uow, shared.clock))
