"""初期データの CSV の形(FN-048・DC-177)。ファイルと列の名前はテーブルと列の物理名。"""

from __future__ import annotations

import csv
import datetime as dt
import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from ...domain.access_codes import CONTACT, EMPLOYEE, USER_TYPE_BY_ROLE

MAX_FILE_BYTES = 5 * 1024 * 1024  # 読む前に見る上限
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")  # 制御文字と改行
_INTEGER = re.compile(r"[0-9]{1,19}")
_RATE = re.compile(r"[0-9]{1,3}(\.[0-9])?")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
HEADER_ITEM, FILE_ITEM = "見出し", "ファイル"


@dataclass(frozen=True)
class RowError:
    line_no: int  # 見出しを除いて 1 から。ファイル全体の誤りは 0
    item: str
    reason: str


@dataclass(frozen=True)
class Column:
    name: str
    label: str
    parse: Callable[[str], object]  # 形が違えば ValueError(理由)
    required: bool = True


def _text(max_length: int):
    def parse(value: str) -> str:
        if len(value) > max_length:
            raise ValueError(f"{max_length} 字を超えています")
        if _CONTROL.search(value):
            raise ValueError("使えない文字があります")
        return value

    return parse


def _integer(maximum: int, minimum: int = 0):
    def parse(value: str) -> int:
        if not _INTEGER.fullmatch(value) or not minimum <= int(value) <= maximum:
            raise ValueError(f"{minimum} 以上の整数ではないか、大きすぎます")
        return int(value)

    return parse


def _boolean(value: str) -> bool:
    if value not in ("true", "false"):
        raise ValueError("true か false にしてください")
    return value == "true"


def _date(value: str) -> dt.date:
    if _DATE.fullmatch(value):
        try:
            return dt.date.fromisoformat(value)
        except ValueError:
            pass
    raise ValueError("YYYY-MM-DD の日付ではありません")


def _rate(value: str) -> Decimal:
    if not _RATE.fullmatch(value):
        raise ValueError("整数 3 桁・小数 1 桁までの数ではありません")
    return Decimal(value)


def _one_of(*allowed: str):
    def parse(value: str) -> str:
        if value not in allowed:
            raise ValueError("区分の値ではありません")
        return value

    return parse


@dataclass(frozen=True)
class TableFormat:
    table: str
    key: tuple[str, ...]
    columns: tuple[Column, ...]

    def label(self, *names: str) -> str:
        labels = {column.name: column.label for column in self.columns}
        return "・".join(labels[name] for name in names)


_C = Column
# 扱う順(参照される値を先に入れる)
FORMATS: tuple[TableFormat, ...] = (
    TableFormat(
        "device_category",
        ("class_code",),
        (
            _C("class_code", "分類コード", _text(2)),
            _C("class_name", "分類名", _text(40)),
            _C("class_rank", "管理段階", _integer(2_147_483_647)),
            _C("license_check_required", "販売許可確認要否", _boolean),
        ),
    ),
    TableFormat(
        "license_kind",
        ("license_type_code",),
        (
            _C("license_type_code", "許可種別コード", _text(4)),
            _C("license_type_name", "許可種別名", _text(60)),
            _C("max_class_code", "上限医療機器分類", _text(2)),
        ),
    ),
    TableFormat(
        "sales_office",
        ("office_code",),
        (
            _C("office_code", "営業所コード", _text(4)),
            _C("office_name", "営業所名", _text(60)),
            _C("office_type", "拠点区分", _one_of("本社", "営業所")),
            _C("phone_no", "電話番号", _text(20), required=False),
        ),
    ),
    TableFormat(
        "distribution_center",
        ("center_code",),
        (
            _C("center_code", "物流センターコード", _text(4)),
            _C("center_name", "物流センター名", _text(60)),
            _C("wms_site_code", "WMS の拠点コード", _text(20), required=False),
            _C("saturday_open", "土曜稼働", _boolean),
            _C("center_status", "状態", _one_of("稼働", "停止")),
        ),
    ),
    TableFormat(
        "tax_type",
        ("tax_code", "valid_from"),
        (
            _C("tax_code", "税区分コード", _text(4)),
            _C("valid_from", "適用開始日", _date),
            _C("valid_to", "適用終了日", _date),
            _C("tax_name", "税区分名", _text(40)),
            _C("tax_rate", "税率", _rate),
            _C("accounting_tax_code", "会計税区分コード", _text(10), required=False),
        ),
    ),
    TableFormat(
        "number_sequence",
        ("number_type",),
        (_C("number_type", "番号種類", _text(64)), _C("next_value", "次番号", _integer(2**63 - 1, 1))),
    ),
    TableFormat(
        "role",
        ("role_code",),
        (
            # 役割は固定の 15 個(EN-005・DC-177)
            _C("role_code", "役割コード", _one_of(*USER_TYPE_BY_ROLE)),
            _C("role_name", "役割名", _text(60)),
            _C("user_type", "利用者区分", _one_of(EMPLOYEE, CONTACT)),
            _C("role_description", "説明", _text(400), required=False),
        ),
    ),
)


@dataclass(frozen=True)
class Row:
    line_no: int
    values: dict  # 形の誤りがある列は持たない


def _parse_row(line_no: int, raw: dict[str, str], table_format: TableFormat, errors: list[RowError]) -> Row:
    values = {}
    for column in table_format.columns:
        value = raw[column.name]
        if value == "":
            if column.required:
                errors.append(RowError(line_no, column.label, "必須です"))
            else:
                values[column.name] = None
            continue
        try:
            values[column.name] = column.parse(value)
        except ValueError as error:
            errors.append(RowError(line_no, column.label, str(error)))
    return Row(line_no, values)


def read_file(path: Path, table_format: TableFormat) -> tuple[list[Row], list[RowError]]:
    """全部の行を読み、形の誤りを全部返す。理由には入力の値を写さない。"""
    if path.stat().st_size > MAX_FILE_BYTES:
        return [], [RowError(0, FILE_ITEM, "ファイルが大きすぎます（上限 5 MB）")]
    try:
        with path.open(encoding="utf-8-sig", newline="") as source:
            records = list(csv.reader(source, strict=True))
    except (UnicodeDecodeError, csv.Error):
        return [], [RowError(0, FILE_ITEM, "UTF-8 の CSV として読めません")]
    names = [column.name for column in table_format.columns]
    if not records or sorted(records[0]) != sorted(names):
        return [], [RowError(0, HEADER_ITEM, "1 行目は列の物理名にしてください: " + ",".join(names))]
    header, rows, errors = records[0], [], []
    for line_no, record in enumerate(records[1:], start=1):
        if not record:
            continue
        if len(record) != len(header):
            errors.append(RowError(line_no, FILE_ITEM, "列の数が見出しと違います"))
            continue
        rows.append(_parse_row(line_no, dict(zip(header, record)), table_format, errors))
    return rows, errors
