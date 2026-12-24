"""認証の仕組みに頼む処理の段の順と失敗の扱い(DC-178・DC-189)。

段の順は 検査 → 版の比較と更新 → 操作記録 → セッションの削除 → 認証の仕組みに頼む → コミット。
"""
from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable

from ..common import BusinessError
from .ports import AccessUnitOfWorkFactory

log = logging.getLogger("growthnow_trial.access")


def session_hash(session_id: str) -> str:
    return hashlib.sha256(session_id.encode()).hexdigest()


class ProviderCalls:
    """認証の仕組みへの依頼。失敗は 500 INTERNAL_ERROR にして取引ごと戻す。

    undo は、後の依頼かコミットが失敗したときに、済んだ依頼を戻す呼び出し(戻せない依頼は渡さない)。
    """

    def __init__(self):
        self.asked = False
        self.undos: list[Callable[[], None]] = []

    def __call__(self, method: Callable, *args, undo: Callable[[], None] | None = None, **kwargs):
        try:
            result = method(*args, **kwargs)
        except BusinessError:
            raise
        except Exception as exc:
            log.error("認証の仕組みへの依頼が失敗した（%s）", type(exc).__name__)
            raise BusinessError("INTERNAL_ERROR", logged=True) from exc
        self.asked = True
        if undo is not None:
            self.undos.append(undo)
        return result

    def undo_all(self) -> bool:
        """済んだ依頼を逆の順に戻す。1 つが失敗しても残りは戻す。全部戻せたら True。"""
        done = True
        for undo in reversed(self.undos):
            try:
                undo()
            except Exception as exc:  # noqa: BLE001
                log.error("認証の仕組みの戻しが失敗した（%s）", type(exc).__name__)
                done = False
        return done


def run_with_provider(uow_factory: AccessUnitOfWorkFactory, work: Callable):
    """work(uow, ask) を 1 つの取引で行う。途中の依頼かコミットが失敗したら、済んだ依頼を戻す。"""
    ask = ProviderCalls()
    try:
        with uow_factory() as uow:
            return work(uow, ask)
    except BusinessError:
        ask.undo_all()
        raise
    except Exception as exc:
        if not ask.asked:
            raise
        undone = ask.undo_all()
        log.error("認証の仕組みへ頼んだ後のコミットが失敗した（%s）。認証の側の戻し: %s",
                  type(exc).__name__,
                  "無し（認証の側の変更は残る）" if not ask.undos else ("済" if undone else "失敗"))
        raise BusinessError("INTERNAL_ERROR", logged=True) from exc
