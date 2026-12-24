"""権限の表・画面の一覧が設計の原本と一致することと、層の依存の向き(DB は要らない)。"""
from __future__ import annotations

import ast
import pathlib

import yaml

from growthnow_trial.application.access_app.screens import SCREENS
from growthnow_trial.domain.access import API_PERMISSIONS
from growthnow_trial.domain.access import role as r

ROOT = pathlib.Path(__file__).resolve().parents[4]
PACKAGE = ROOT / "src/growthnow_trial"

# SH の印と役割コードの対応(EN-005。openapi の先頭の説明)
STAKEHOLDERS = {
    "SH-01": r.SALES, "SH-02": r.SALES_ADMIN, "SH-03": r.LOGISTICS, "SH-04": r.ACCOUNTING,
    "SH-05": r.QA_REGULATORY, "SH-06": r.IT_ADMIN, "SH-08": r.HOSPITAL_ORDER, "SH-09": r.HOSPITAL_CONSUMPTION,
    "SH-10": r.HOSPITAL_INVOICE, "SH-19": r.ACCOUNTING_MANAGER, "SH-20": r.PRODUCT, "SH-21": r.CONSIGNMENT_SALES,
    "SH-22": r.INVOICE_MAILING, "営業所長": r.BRANCH_MANAGER, "内部監査": r.INTERNAL_AUDIT,
}


def _role(value: str) -> str:
    return STAKEHOLDERS.get(value, value)


def _yaml(path: str):
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return yaml.load((ROOT / path).read_text(encoding="utf-8"), Loader=loader)


def test_権限の表はopenapiの全部のAPIのx_rolesと一致する():
    expected = {}
    for path, item in _yaml("specs/design/sales/openapi.yaml")["paths"].items():
        for method, operation in item.items():
            if isinstance(operation, dict) and "x-id" in operation:
                roles = frozenset(_role(v) for v in operation.get("x-roles") or [] if v != "ログインの前（誰でも）")
                expected[operation["x-id"]] = (method.upper(), path, roles)
    actual = {p.api_id: (p.method, p.path, p.roles) for p in API_PERMISSIONS}
    assert len(actual) == len(API_PERMISSIONS)
    assert actual == expected


def test_画面の一覧は設計の画面一覧の番号と名前と役割と一致する():
    expected = {item["id"]: (item["name"], frozenset(_role(v) for v in item.get("roles") or []))
                for item in _yaml("docs/02-design/02-screens/screens.yaml")["items"]}
    actual = {s.screen_id: (s.screen_name, s.roles) for s in SCREENS}
    assert actual == expected


def _imports(path: pathlib.Path):
    """(読み込むモジュールの名前)。相対の読み込みは絶対の名前にする。"""
    package = path.relative_to(PACKAGE.parent).with_suffix("").parts[:-1]
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = list(package[: len(package) - node.level + 1]) if node.level else []
            yield ".".join(base + ([node.module] if node.module else []))


def _violations(layer: str, allowed_prefixes: tuple[str, ...], banned: tuple[str, ...]) -> list[str]:
    found = []
    for path in (PACKAGE / layer).rglob("*.py"):
        for name in _imports(path):
            inside = name.startswith("growthnow_trial")
            if (inside and not name.startswith(allowed_prefixes)) or name.split(".")[0] in banned:
                found.append(f"{path.relative_to(PACKAGE)}: {name}")
    return found


_OUTSIDE = ("fastapi", "starlette", "sqlalchemy", "psycopg", "pydantic")


def test_domainはほかの層と外の道具に依存しない():
    assert _violations("domain", ("growthnow_trial.domain",), _OUTSIDE) == []


def test_applicationはadapterを読まない():
    allowed = ("growthnow_trial.domain", "growthnow_trial.application")
    assert _violations("application", allowed, _OUTSIDE) == []
