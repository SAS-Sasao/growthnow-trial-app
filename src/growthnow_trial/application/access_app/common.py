"""認証の仕組みに頼む処理の段の順と失敗の扱い(DC-178・DC-189)。

段の順は 検査 → 版の比較と更新 → 操作記録 → セッションの削除 → 認証の仕組みに頼む → コミット。
"""
from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable

from ..common import BusinessError, UnitOfWorkFactory

log = logging.getLogger("growthnow_trial.access")


def session_hash(session_id: str) -> str:
    return hashlib.sha256(session_id.encode()).hexdigest()


class ProviderCalls:
    """認証の仕組みへの依頼。失敗は 500 INTERNAL_ERROR にして取引ごと戻す。"""

    def __init__(self):
        self.asked = False

    def __call__(self, method: Callable, *args, **kwargs):
        try:
            result = method(*args, **kwargs)
        except BusinessError:
            raise
        except Exception as exc:
            log.error("認証の仕組みへの依頼が失敗した（%s）", type(exc).__name__)
            raise BusinessError("INTERNAL_ERROR", logged=True) from exc
        self.asked = True
        return result


def run_with_provider(uow_factory: UnitOfWorkFactory, work: Callable, compensate: Callable | None = None):
    """work(uow, ask) を 1 つの取引で行う。依頼の後のコミットの失敗は compensate で戻してログに出す。"""
    ask = ProviderCalls()
    try:
        with uow_factory() as uow:
            return work(uow, ask)
    except BusinessError:
        raise
    except Exception as exc:
        if not ask.asked:
            raise
        undone = True
        if compensate is not None:
            try:
                compensate()
            except Exception:  # noqa: BLE001
                undone = False
        log.error("認証の仕組みへ頼んだ後のコミットが失敗した（%s）。認証の側の戻し: %s",
                  type(exc).__name__,
                  "無し（認証の側の変更は残る）" if compensate is None else ("済" if undone else "失敗"))
        raise BusinessError("INTERNAL_ERROR", logged=True) from exc
