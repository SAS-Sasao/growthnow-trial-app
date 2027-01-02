"""FastAPI の組み立て(MD-28)。ユースケースは adapter.bootstrap が組み立てる。"""

from __future__ import annotations

import logging
import weakref
from collections.abc import Callable, Sequence

from fastapi import APIRouter, FastAPI
from fastapi.responses import JSONResponse

from ...domain.access import API_PERMISSIONS
from ..bootstrap import Composition, UseCases
from . import routes_admin, routes_auth, routes_master_org, routes_master_party, routes_master_price
from .gate import DropQueryString, Gate
from .problem import register_handlers


def create_app(parts: Composition) -> FastAPI:
    """組み立てた部品を載せた FastAPI。"""
    settings = parts.settings
    master = (
        routes_master_party.build_router(parts.master_party),
        routes_master_price.build_router(parts.master_price),
        routes_master_org.build_router(parts.master_org),
    )
    app = build_app(
        parts.cases,
        public_urls=settings.public_urls,
        local=settings.local,
        local_login=settings.auth_mode == "stub",
        db_ok=settings.db_ok,
        extra_routers=master,
    )
    app.state.authorize_request = parts.authorize
    app.state.identity_provider = parts.identity_provider
    app.state.clock = parts.clock
    app.state.master_reader = parts.master_reader
    app.state.initial_data = parts.master_org.initial_data
    app.state.check_sales_license = parts.master_org.check_sales_license
    weakref.finalize(app, parts.engine.dispose)
    return app


def build_app(
    cases: UseCases,
    *,
    public_urls: dict[str, str],
    local: bool,
    local_login: bool,
    db_ok: Callable[[], bool],
    extra_routers: Sequence[APIRouter] = (),
) -> FastAPI:
    # API の定義の原本は specs/design/sales/openapi.yaml。自動の画面と定義は出さない
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False)

    @app.get("/health")
    def health() -> JSONResponse:
        ok = db_ok()
        state = "ok" if ok else "ng"
        return JSONResponse({"status": state, "db": state}, status_code=200 if ok else 503)

    routers = (
        routes_auth.build_router(cases, local_login=local_login),
        routes_admin.build_router(cases),
        *extra_routers,
    )
    # 権限の表に無い道を /api/ に作れないようにする(入口の確認を通らない道を作らない)
    known = {(p.method, p.path) for p in API_PERMISSIONS}
    for router in routers:
        for route in router.routes:
            for method in route.methods:
                if (method, route.path) not in known:
                    raise RuntimeError(f"権限の表に無い API: {method} {route.path}")
        app.include_router(router)

    register_handlers(app)
    Gate(public_urls=public_urls, local=local).install(app)
    access_log = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, DropQueryString) for f in access_log.filters):
        access_log.addFilter(DropQueryString())
    return app
