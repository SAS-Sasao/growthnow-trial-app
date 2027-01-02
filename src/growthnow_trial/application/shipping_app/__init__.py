"""出荷の処理(MD-14)。いまあるのは 90 日未満の了承だけ。"""

from .short_expiry_consent import RecordShortExpiryConsent

__all__ = ["RecordShortExpiryConsent"]
