"""医療機関・請求先の処理で共通に使う部品(操作記録と、同時の登録の読み替え)。"""
from __future__ import annotations

import contextlib
from collections.abc import Mapping

from ..audit_app import RecordOperation
from ..common import Clock, ConcurrencyConflict, DuplicateKey


class PartyCase:
    """uow は institutions・billing_parties・codes を持つ。"""

    def __init__(self, uow_factory, clock: Clock):
        self.uow_factory = uow_factory
        self.clock = clock

    def _record(self, uow, who: tuple[str, str | None], operation_type: str, function_id: str, table: str,
                key: str | None, detail: str | None = None, institution_code: str | None = None) -> None:
        RecordOperation(uow.operation_logs, self.clock).record(
            user_id=who[0], client_address=who[1], operation_type=operation_type, function_id=function_id,
            target_table=table, target_key=key, operation_detail=detail, institution_code=institution_code)


def changed_names(labels: Mapping[str, str], before: Mapping, after: Mapping) -> str:
    """操作内容は変えた項目の名前だけ(値は入れない。DC-194)。"""
    return "、".join(label for name, label in labels.items() if name in after and after[name] != before.get(name))


@contextlib.contextmanager
def first_registration_race():
    """版の行がまだ無いときに 2 人が同時に作ると、後の 1 人は版の衝突にする。"""
    try:
        yield
    except DuplicateKey:
        raise ConcurrencyConflict() from None
