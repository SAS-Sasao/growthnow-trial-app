"""起動の確認用の仮の API。GET /health だけを返す。実装チームが業務の API に置き換える前提。

接続先は libpq の環境変数（PGHOST・PGPORT・PGUSER・PGPASSWORD・PGDATABASE）で渡す。
"""
from __future__ import annotations

import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse

# API の定義の原本は specs/design/sales/openapi.yaml。仮の段では自動の画面と定義を出さない
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def db_ok() -> bool:
    """DB に select 1 を投げて答えが返るか。"""
    try:
        with psycopg.connect(connect_timeout=3) as conn:
            return conn.execute("select 1").fetchone() == (1,)
    except psycopg.Error:
        return False


@app.get("/health")
def health() -> JSONResponse:
    ok = db_ok()
    state = "ok" if ok else "ng"
    return JSONResponse({"status": state, "db": state}, status_code=200 if ok else 503)
