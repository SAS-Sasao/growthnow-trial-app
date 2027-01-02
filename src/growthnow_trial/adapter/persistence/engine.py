"""DB の接続。READ COMMITTED(PostgreSQL の既定)。"""

from __future__ import annotations

from sqlalchemy import URL, create_engine
from sqlalchemy.engine import Engine

# 行を待つのは 5 秒まで(DP-04)。文は 50 秒まで(DP-09)
_OPTIONS = "-c lock_timeout=5000 -c statement_timeout=50000 -c TimeZone=Asia/Tokyo"


def make_engine(
    *, host: str | None, port: str | None, database: str | None, user: str | None, password: str | None, **kwargs
) -> Engine:
    """指定の無い値は libpq の既定に任せる。"""
    url = URL.create(
        "postgresql+psycopg",
        username=user or None,
        password=password or None,
        host=host or None,
        port=int(port) if port else None,
        database=database or None,
    )
    # hide_parameters: 例外やログに SQL の値(氏名・メールアドレスなど)を出さない
    return create_engine(
        url,
        hide_parameters=True,
        pool_pre_ping=True,
        connect_args={"options": _OPTIONS, "connect_timeout": 5},
        **kwargs,
    )
