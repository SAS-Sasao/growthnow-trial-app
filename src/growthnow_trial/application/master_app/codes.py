"""画面の選択肢に使うコードの一覧(API-062)。"""

from __future__ import annotations

from ..common import BusinessError, business_date
from .party_common import PartyCase


class ListCodes(PartyCase):
    def list(self, kind: str) -> list[dict]:
        with self.uow_factory() as uow:
            rows = uow.codes.list(kind, business_date(self.clock()))
        if rows is None:
            raise BusinessError("NOT_FOUND")
        return rows
