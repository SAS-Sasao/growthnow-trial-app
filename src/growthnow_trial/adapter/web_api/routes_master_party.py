"""API: 医療機関・請求先・短期限品了承。"""
from __future__ import annotations

from fastapi import APIRouter

from ..bootstrap.master_party import PartyCases


def build_router(cases: PartyCases) -> APIRouter:
    router = APIRouter()
    return router
