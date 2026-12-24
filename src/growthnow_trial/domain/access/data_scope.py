"""見られる医療機関の範囲(DC-186・DC-191)。"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .role import BRANCH_MANAGER, CONSIGNMENT_SALES, HOSPITAL_CONSUMPTION, HOSPITAL_INVOICE, HOSPITAL_ORDER, SALES

HOSPITAL_ROLES = frozenset({HOSPITAL_ORDER, HOSPITAL_CONSUMPTION, HOSPITAL_INVOICE})
ASSIGNED_ROLES = frozenset({SALES, CONSIGNMENT_SALES})  # 担当の医療機関


@dataclass(frozen=True)
class DataScope:
    """institution_codes が None なら全部。"""

    institution_codes: frozenset[str] | None

    @staticmethod
    def decide(usable_roles: Iterable[str], *, own: Iterable[str], assigned: Iterable[str],
               office: Iterable[str]) -> "DataScope":
        """その API を呼べる役割だけの中で広い方を取る。own・assigned・office は各範囲の医療機関コード。"""
        codes: set[str] = set()
        for role in usable_roles:
            if role in HOSPITAL_ROLES:
                codes.update(own)
            elif role in ASSIGNED_ROLES:
                codes.update(assigned)
            elif role == BRANCH_MANAGER:
                codes.update(office)
            else:
                return DataScope(None)
        return DataScope(frozenset(codes))
