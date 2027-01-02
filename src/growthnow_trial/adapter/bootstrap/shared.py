"""業務ごとの組み立てに渡す、共通の部品。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from ...application.common import Clock
from ..persistence import SqlAlchemyUnitOfWork


@dataclass(frozen=True)
class Shared:
    engine: Engine
    clock: Clock

    def uow_factory(self, **repositories: Callable[[Session], object]) -> Callable[[], SqlAlchemyUnitOfWork]:
        """例: shared.uow_factory(products=SqlProductRepository) で開いた uow は uow.products を持つ。"""
        return lambda: SqlAlchemyUnitOfWork(self.engine, **repositories)
