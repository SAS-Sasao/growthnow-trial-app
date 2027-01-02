"""UnitOfWork の実装。セッションを 1 つ持ち、成功でコミット・例外でロールバック(DP-01)。"""

from __future__ import annotations

from collections.abc import Callable

from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from .errors import translate
from .operation_log import SqlOperationLogRepository
from .outbox import OutboxTable
from .users import SqlSessionStore, SqlUserRepository

_TAKEN = frozenset({"engine", "repositories", "session", "users", "sessions", "operation_logs", "outbox"})


class SqlAlchemyUnitOfWork:
    """repositories は「属性の名前=セッションを受けて作る型」。業務ごとのリポジトリをここで足す。"""

    def __init__(self, engine: Engine, **repositories: Callable[[Session], object]):
        if _TAKEN & set(repositories):
            raise ValueError(f"もう使っている名前: {sorted(_TAKEN & set(repositories))}")
        self.engine = engine
        self.repositories = repositories

    def __enter__(self) -> "SqlAlchemyUnitOfWork":
        self.session = Session(self.engine)
        self.users = SqlUserRepository(self.session)
        self.sessions = SqlSessionStore(self.session)
        self.operation_logs = SqlOperationLogRepository(self.session)
        self.outbox = OutboxTable(self.session)
        for name, factory in self.repositories.items():
            setattr(self, name, factory(self.session))
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            if exc_type is None:
                try:
                    self.session.commit()
                except DBAPIError as error:
                    translated = translate(error)
                    if translated is None:
                        raise
                    raise translated from None
            else:
                self.session.rollback()
        finally:
            self.session.close()
        translated = translate(exc) if exc is not None else None
        if translated is not None:
            raise translated from None
