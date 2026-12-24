"""API: 暦・発行元・期限の知らせ。"""
from __future__ import annotations

from fastapi import APIRouter

from ..bootstrap.master_org import OrgCases


def build_router(cases: OrgCases) -> APIRouter:
    router = APIRouter()
    return router
