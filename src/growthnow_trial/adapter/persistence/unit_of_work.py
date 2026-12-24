"""UnitOfWork の実装。セッションを 1 つ持ち、成功でコミット・例外でロールバック(DP-01)。"""
from __future__ import annotations

from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from ...application.common import DuplicateKey, LockTimeout
from .operation_log import SqlOperationLogRepository
from .users import SqlSessionStore, SqlUserRepository


def _translate(exc: BaseException) -> Exception | None:
    if not isinstance(exc, DBAPIError):
        return None
    state = getattr(exc.orig, "sqlstate", None)
    if state in ("55P03", "40P01"):  # 待ちの上限・行き詰まり(もう一度の操作で通る)
        return LockTimeout()
    if state == "23505":
        return DuplicateKey()
    return None


class SqlAlchemyUnitOfWork:
    def __init__(self, engine: Engine):
        self.engine = engine

    def __enter__(self) -> "SqlAlchemyUnitOfWork":
        self.session = Session(self.engine)
        self.users = SqlUserRepository(self.session)
        self.sessions = SqlSessionStore(self.session)
        self.operation_logs = SqlOperationLogRepository(self.session)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            if exc_type is None:
                try:
                    self.session.commit()
                except DBAPIError as error:
                    translated = _translate(error)
                    if translated is None:
                        raise
                    raise translated from None
            else:
                self.session.rollback()
        finally:
            self.session.close()
        translated = _translate(exc) if exc is not None else None
        if translated is not None:
            raise translated from None
