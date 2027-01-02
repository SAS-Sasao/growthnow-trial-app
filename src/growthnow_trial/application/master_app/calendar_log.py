"""暦の保存の操作記録に残す対象と内容(DC-194)。変えた日と項目の名前だけで、値は入れない。"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping, Sequence

LABELS = {"is_business_day": "営業日", "holiday_name": "祝日名", "is_operating": "稼働"}
LISTED_DAYS = 20  # 日ごとに書く上限。超えたら件数と範囲にする(操作内容の桁に収める)


def log_key(center_code: str | None, dates: Sequence[dt.date]) -> str:
    """年。センター稼働日は「センター/年」。"""
    first, last = min(dates).year, max(dates).year
    years = str(first) if first == last else f"{first}〜{last}"
    return f"{center_code}/{years}" if center_code else years


def _labels(names: Sequence[str]) -> str:
    return "・".join(LABELS[name] for name in names)


def log_detail(changed: Mapping[dt.date, Sequence[str]], deleted: Sequence[dt.date]) -> str:
    """changed は日付ごとの変えた項目、deleted は既定に戻した日。"""
    if len(changed) + len(deleted) <= LISTED_DAYS:
        parts = [f"{day} {_labels(changed[day])}".rstrip() for day in sorted(changed)]
        return "、".join(parts + [f"{day} 既定に戻す" for day in sorted(deleted)])
    parts = []
    if changed:
        used = [name for name in LABELS if any(name in names for names in changed.values())]
        items = f"の{_labels(used)}" if used else ""
        parts.append(f"変更 {len(changed)} 日（{min(changed)}〜{max(changed)}）{items}")
    if deleted:
        parts.append(f"既定に戻す {len(deleted)} 日（{min(deleted)}〜{max(deleted)}）")
    return "、".join(parts)
