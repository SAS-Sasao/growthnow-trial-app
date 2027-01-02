"""認証(MD-26)。本番の実装(Cognito)は本番の環境を作る段で作る(DC-190)。"""

from .cookie import SessionCookie
from .local import LocalIdentityProvider

__all__ = ["LocalIdentityProvider", "SessionCookie"]
