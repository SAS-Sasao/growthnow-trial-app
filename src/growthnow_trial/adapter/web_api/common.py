"""ルータで共通に使う部品(要求した人・見られる範囲・検索の並びとページ)。"""

from __future__ import annotations

import datetime as dt
from typing import Annotated

from fastapi import Query, Request

from ...application.common import JST, invalid

# openapi の parameters の page・size。使い方: page: Page = 1, size: Size = 50
Page = Annotated[int, Query(ge=1, le=100_000)]
Size = Annotated[int, Query(ge=1, le=100)]


def actor(request: Request) -> dict:
    """ユースケースに渡す actor_id と client_address。"""
    return {"actor_id": request.state.principal.user.user_id, "client_address": request.state.client_address}


def data_scope(request: Request) -> frozenset[str] | None:
    """見られる医療機関コード。None は全部。"""
    return request.state.authorization.data_scope.institution_codes


def role_codes(request: Request) -> frozenset[str]:
    return request.state.authorization.role_codes


def sort_keys(value: str | None, allowed: tuple[str, ...], default):
    """ "-operated_at,log_no" の形を (キー, 降順) の並びにする。先頭の - は降順。"""
    if not value:
        return default
    result = []
    for part in value.split(","):
        name = part.strip().lstrip("-")
        if name not in allowed:
            raise invalid("sort", "使えない並び順です")
        if any(name == used for used, _ in result):
            raise invalid("sort", "同じ並び順が重なっています")
        result.append((name, part.strip().startswith("-")))
    return tuple(result)


def choice(field: str, value: str | None, allowed: tuple[str, ...]) -> None:
    """区分の検索条件。指定が無い(空を含む)か、決まった値のどれか。"""
    if value and value not in allowed:
        raise invalid(field, "使えない値です")


def choices(field: str, values: tuple[str, ...], allowed: tuple[str, ...]) -> None:
    """複数選択の条件。個数は選べる値の数まで。"""
    if len(values) > len(allowed):
        raise invalid(field, "選べる値の数を超えています")
    for value in values:
        choice(field, value, allowed)


def aware(value: dt.datetime | None) -> dt.datetime | None:
    """時差の無い日時は JST と読む。"""
    return value.replace(tzinfo=JST) if value and value.tzinfo is None else value


def without_none(row: dict) -> dict:
    """値の無い項目は応答に出さない。"""
    return {key: value for key, value in row.items() if value is not None}


def page_body(items: list, page: int, size: int, total: int) -> dict:
    return {"items": items, "page": page, "size": size, "total": total}
