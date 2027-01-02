"""受注の決まり(MD-01)。いまあるのは販売許可の期限の知らせの分だけ。"""

from .license_expiry import NOTICE_DAYS, ExpiringLicense, expired_first, notice_limit

__all__ = ["NOTICE_DAYS", "ExpiringLicense", "expired_first", "notice_limit"]
