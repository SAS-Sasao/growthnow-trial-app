"""初期データのファイル全体で見る決まり: キーの重なり・参照先・税区分の期間・採番の値(FN-048)。"""

from __future__ import annotations

from collections import defaultdict

from ...domain.access_codes import USER_TYPE_BY_ROLE
from ...domain.master.tax_type import TaxType
from ...domain.master.validity_period import ValidityPeriod
from .initial_data_format import Row, RowError, TableFormat


def key_of(row: Row, table_format: TableFormat) -> tuple | None:
    """キーの列に形の誤りがあれば None。"""
    if any(name not in row.values for name in table_format.key):
        return None
    return tuple(row.values[name] for name in table_format.key)


def check_rows(table_format: TableFormat, rows: list[Row], repository) -> tuple[list[RowError], dict]:
    """(誤り, 今の行をキーで引く表)。今の行はまとめて読む。"""
    keys = [key for key in (key_of(row, table_format) for row in rows) if key is not None]
    existing = repository.existing(table_format.table, table_format.key, keys)
    errors = _duplicate_keys(table_format, rows)
    checks = {
        "license_kind": _missing_class,
        "tax_type": _overlaps,
        "number_sequence": _smaller_value,
        "role": _wrong_user_type,
    }
    check = checks.get(table_format.table)
    if check:
        errors += check(table_format, rows, existing, repository)
    return errors, existing


def _duplicate_keys(table_format: TableFormat, rows: list[Row]) -> list[RowError]:
    lines = defaultdict(list)
    for row in rows:
        key = key_of(row, table_format)
        if key is not None:
            lines[key].append(row.line_no)
    item = table_format.label(*table_format.key)
    return [
        RowError(line_no, item, "同じファイルの中でキーが重なっています")
        for found in lines.values()
        if len(found) > 1
        for line_no in found
    ]


def _missing_class(table_format, rows, existing, repository) -> list[RowError]:
    codes = {key[0] for key in repository.existing("device_category", ("class_code",), [])}
    return [
        RowError(row.line_no, table_format.label("max_class_code"), "医療機器分類に無いコードです")
        for row in rows
        if "max_class_code" in row.values and row.values["max_class_code"] not in codes
    ]


def _wrong_user_type(table_format, rows, existing, repository) -> list[RowError]:
    """役割ごとの利用者区分は固定の表と同じ(EN-005)。"""
    return [
        RowError(row.line_no, table_format.label("user_type"), "役割コードの利用者区分と違います")
        for row in rows
        if "role_code" in row.values
        and "user_type" in row.values
        and row.values["user_type"] != USER_TYPE_BY_ROLE[row.values["role_code"]]
    ]


def _overlaps(table_format, rows, existing, repository) -> list[RowError]:
    """今の表にファイルを当てた後の、全部の行で見る。"""
    errors, lines = [], {}
    after = {
        key: TaxType(stored["tax_code"], ValidityPeriod(stored["valid_from"], stored["valid_to"]))
        for key, stored in existing.items()
    }
    for row in rows:
        key = key_of(row, table_format)
        if key is None or "valid_to" not in row.values:
            continue
        if row.values["valid_to"] < row.values["valid_from"]:
            errors.append(RowError(row.line_no, table_format.label("valid_to"), "適用開始日より前です"))
            continue
        after[key] = TaxType(key[0], ValidityPeriod(row.values["valid_from"], row.values["valid_to"]))
        lines[after[key]] = row.line_no
    return errors + [
        RowError(lines[version], table_format.label("valid_from"), "同じ税区分の適用期間が重なります")
        for version in TaxType.overlapping(after.values())
        if version in lines
    ]


def _smaller_value(table_format, rows, existing, repository) -> list[RowError]:
    errors = []
    for row in rows:
        stored = existing.get(key_of(row, table_format))
        if stored and "next_value" in row.values and row.values["next_value"] < stored["next_value"]:
            errors.append(RowError(row.line_no, table_format.label("next_value"), "今の次番号より小さくできません"))
    return errors
