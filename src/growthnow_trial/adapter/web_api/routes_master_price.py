"""API: 商品・契約単価。"""
from __future__ import annotations

from fastapi import APIRouter

from ..bootstrap.master_price import PriceCases


def build_router(cases: PriceCases) -> APIRouter:
    router = APIRouter()
    return router
