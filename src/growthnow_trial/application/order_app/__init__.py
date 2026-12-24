"""受注の処理(MD-13)。この周は販売許可の期限の知らせだけ。"""
from .check_sales_license import CheckSalesLicense
from .license_notice import NotifyExpiringLicenses

__all__ = ["CheckSalesLicense", "NotifyExpiringLicenses"]
