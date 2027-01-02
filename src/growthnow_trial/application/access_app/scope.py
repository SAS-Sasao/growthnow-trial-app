"""見られる医療機関の範囲を、ほかの業務の組み立てへ渡す(決まりは domain.access.DataScope)。"""

from __future__ import annotations

from ...domain.access import DataScope


def visible_institutions(roles: frozenset[str], *, own, assigned, office) -> frozenset[str] | None:
    """見られる医療機関コード。None は全部。"""
    return DataScope.decide(roles, own=own, assigned=assigned, office=office).institution_codes
