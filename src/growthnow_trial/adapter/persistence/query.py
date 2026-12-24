"""SQL の組み立ての共通の部品。

表と列の名前はコードの中の固定の値だけを渡す(利用者の入力を名前にしない)。値は束縛で渡す。
"""
from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping

_IDENTIFIER = re.compile(r"[a-z_][a-z0-9_]*")


def identifier(name: str) -> str:
    """表と列の名前の形だけを通す(念のための守り)。"""
    if not _IDENTIFIER.fullmatch(name):
        raise ValueError("表か列の名前の形が違う")
    return name


def key_condition(key: Iterable[str]) -> str:
    return " AND ".join(f"{identifier(name)} = :k_{name}" for name in key)


def key_params(key: Mapping) -> dict:
    return {f"k_{name}": value for name, value in key.items()}


def order_by(sort: Iterable[tuple[str, bool]], columns: Mapping[str, str]) -> str:
    """(キー, 降順) の並びを ORDER BY の中身にする。columns はキーごとの列の式(固定の値)。"""
    return ", ".join(f"{columns[name]} {'DESC NULLS LAST' if desc else 'ASC'}" for name, desc in sort)


def like_contains(value: str) -> str:
    """部分一致の LIKE の値。% と _ は文字として探す。"""
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def scope_condition(column: str, institution_codes: Collection[str] | None) -> tuple[str, dict]:
    """見られる医療機関の範囲の条件。None は全部。"""
    if institution_codes is None:
        return "TRUE", {}
    return f"{column} = ANY(:scope_codes)", {"scope_codes": sorted(institution_codes)}
