"""設計の原本から手で写した表を、原本と照合する(DB は要らない)。"""
from __future__ import annotations

import ast
import csv
import functools
import pathlib
import re
from unittest.mock import MagicMock

import yaml

from growthnow_trial import seed_local
from growthnow_trial.adapter.web_api import problem
from growthnow_trial.adapter.web_api.factory import build_app
from growthnow_trial.application.common import MESSAGES
from growthnow_trial.domain.access import API_PERMISSIONS

ROOT = pathlib.Path(__file__).resolve().parents[4]
PACKAGE = ROOT / "src/growthnow_trial"
OPENAPI = "specs/design/sales/openapi.yaml"
LOG_NAMES = "src/web/internal/src/screens/logNames.ts"

# openapi と違ってよい所。(API, 項目, 見るもの): 理由
BODY_EXCEPTIONS = {
    ("API-088", "contact.email", "必須"):
        "設計へ問合せ中。openapi は必須、単体テスト仕様 UT-1479 は無いとき 422 MAIL_NOT_REGISTERED",
}


def _text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


@functools.cache
def _yaml(path: str):
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return yaml.load(_text(path), Loader=loader)


def _operations(document: dict) -> dict[tuple[str, str], dict]:
    return {(method.upper(), path): operation
            for path, item in document["paths"].items()
            for method, operation in item.items() if isinstance(operation, dict)}


# ---- 見本データを入れる順

def test_見本データを入れる順の表はschema_sqlのCREATE_TABLEにある():
    tables = set(re.findall(r"^CREATE TABLE (\w+)", _text("db/schema.sql"), re.MULTILINE))
    assert [name for name in seed_local.ORDER if name not in tables] == []


# ---- 要求の本文

@functools.cache
def _app_openapi() -> dict:
    app = build_app(MagicMock(), public_urls={"社員": "http://internal.test", "医療機関担当者": "http://portal.test"},
                    local=True, local_login=True, db_ok=lambda: True)
    return app.openapi()


def _fields(document: dict, schema: dict, name: str = "") -> dict[tuple[str, str], object]:
    """本文の形を {(項目, 見るもの): 値} に開く。見るのは項目の有無・型・桁・必須・enum・下限。"""
    while "$ref" in schema:
        target = document
        for part in schema["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        schema = target
    if "anyOf" in schema:  # 省ける項目(X | None)と、空にできる項目(X | "" | None)
        [schema] = [s for s in schema["anyOf"] if s.get("type") != "null" and s.get("const") != ""]
        return _fields(document, schema, name)
    found = {(name, "型"): schema.get("type")}
    for key, label in (("maxLength", "桁"), ("enum", "enum"), ("minimum", "下限")):
        if key in schema:
            found[(name, label)] = schema[key]
    if schema.get("format") == "date":
        found[(name, "日付")] = True
    required = set(schema.get("required") or [])
    for child, value in (schema.get("properties") or {}).items():
        path = f"{name}.{child}" if name else child
        found.update(_fields(document, value, path))
        found[(path, "必須")] = child in required
    if "items" in schema:
        found.update(_fields(document, schema["items"], name + "[]"))
    return found


def _body(document: dict, operation: dict) -> dict:
    content = operation.get("requestBody", {}).get("content", {})
    schema = content.get("application/json", {}).get("schema")
    return _fields(document, schema) if schema else {}


def test_要求の本文の桁と必須とenumはopenapiのrequestBodyと一致する():
    design = _yaml(OPENAPI)
    designed = _operations(design)
    actual = _app_openapi()
    differences, used = [], set()
    checked = 0
    for key, operation in _operations(actual).items():
        if key == ("GET", "/health"):
            continue
        expected, got = _body(design, designed[key]), _body(actual, operation)
        checked += bool(expected or got)
        api_id = designed[key].get("x-id")
        for field in sorted(expected.keys() | got.keys()):
            # openapi が桁を書いていない項目(role_codes の要素)の桁は比べない
            if field[1] == "桁" and field not in expected and (field[0], "型") in expected:
                continue
            if expected.get(field) != got.get(field):
                if (api_id, *field) in BODY_EXCEPTIONS:
                    used.add((api_id, *field))
                else:
                    differences.append(f"{api_id} {field[0]} の{field[1]}: openapi={expected.get(field)!r} "
                                       f"実装={got.get(field)!r}")
    assert checked > 0
    assert differences == []
    assert used == set(BODY_EXCEPTIONS), "直った例外は表から消す"


# ---- 権限の表

def test_権限の表の機能はx_fnに含まれ全部の医療機関はx_data_scopeと一致する():
    designed = {operation["x-id"]: operation for operation in _operations(_yaml(OPENAPI)).values()
                if "x-id" in operation}
    wrong_function = [f"{p.api_id}: {p.function_id}" for p in API_PERMISSIONS
                      if p.function_id not in (designed[p.api_id].get("x-fn") or [])]
    assert wrong_function == []
    expected = {api_id for api_id, operation in designed.items()
                if str(operation.get("x-data-scope", "")).startswith("全部")}
    assert {p.api_id for p in API_PERMISSIONS if p.all_institutions} == expected


# ---- エラーの文と状態コード

def test_エラーの文と状態コードはopenapiのx_error_catalogと一致する():
    catalog = {item["code"]: item for item in _yaml(OPENAPI)["x-error-catalog"]}
    assert set(MESSAGES) == set(problem.STATUS)
    assert {code: (MESSAGES[code], problem.STATUS[code]) for code in MESSAGES} == {
        code: (catalog.get(code, {}).get("message"), catalog.get(code, {}).get("status")) for code in MESSAGES}


def test_作ったAPIのx_error_codesは全部エラーの文を持つ():
    designed = _operations(_yaml(OPENAPI))
    codes = {code for key in _operations(_app_openapi()) if key in designed
             for code in designed[key].get("x-error-codes") or []}
    assert codes
    assert sorted(codes - set(MESSAGES)) == []


# ---- 画面が持つ名前と区分

def _ts_block(path: str, name: str) -> str:
    """`const name ... = {…};` か `[…]` の中身。"""
    match = re.search(rf"const {name}\b[^=]*=\s*[\{{\[](.*?)\n[\}}\]]", _text(path), re.DOTALL)
    assert match, f"{path} に {name} が無い"
    return match.group(1)


def _ts_record(path: str, name: str) -> dict[str, str]:
    lines = [line.strip() for line in _ts_block(path, name).splitlines() if line.strip()]
    pairs = [re.fullmatch(r'"?([\w-]+)"?: "([^"]*)",', line) for line in lines]
    assert all(pairs), f"{name} に読めない行がある"
    keys = [pair[1] for pair in pairs]
    assert len(keys) == len(set(keys)), f"{name} のキーが重なる"
    return {pair[1]: pair[2] for pair in pairs}


def test_操作記録の画面の機能の名前は機能要件の一覧と一致する():
    items = _yaml("docs/01-requirements/03-system/functional-requirements.yaml")["items"]
    expected = {item["id"]: item["name"] for item in items if item.get("status") != "削除"}
    assert _ts_record(LOG_NAMES, "FUNCTION_NAMES") == expected


def test_操作記録の画面のテーブルの名前はエンティティの一覧と一致する():
    entities = {}
    for path in sorted((ROOT / "specs/design/sales/entities").glob("EN-*.yaml")):
        entity = _yaml(str(path.relative_to(ROOT)))
        entities[entity["table"]] = entity["name"]
    names = _ts_record(LOG_NAMES, "TABLE_NAMES")
    assert names
    assert names == {table: entities.get(table) for table in names}


def test_画面の役割の名前はrole_csvと一致する():
    expected = {row["role_code"]: row["role_name"]
                for row in csv.DictReader(_text("seeds/local/role.csv").splitlines())}
    assert _ts_record("src/web/shared/app/roles.ts", "ROLE_NAMES") == expected


def _enum(entity_id: str, column: str) -> list[str]:
    entity = _yaml(f"specs/design/sales/entities/{entity_id}.yaml")
    [attribute] = [a for a in entity["attributes"] if a["column"] == column]
    return re.fullmatch(r"enum\((.*)\)", attribute["type"]).group(1).split(",")


def test_画面の利用状態と操作結果はエンティティのenumと一致する():
    for name, entity_id, column in (("USER_STATUSES", "EN-004", "user_status"),
                                    ("OPERATION_RESULTS", "EN-007", "result")):
        values = re.findall(r'value: "([^"]*)"', _ts_block("src/web/shared/statuses.ts", name))
        assert values == _enum(entity_id, column), name


# ---- 層の向き

def _nodes(tree: ast.AST, *, top_level: bool):
    """木の節。top_level なら関数の中(呼んだときに読む import)は見ない。"""
    for child in ast.iter_child_nodes(tree):
        if top_level and isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        yield child
        yield from _nodes(child, top_level=top_level)


def _imports(path: pathlib.Path, *, top_level: bool = False):
    """読み込むモジュールの絶対の名前(`from a import b` は a と a.b)。"""
    package = path.relative_to(PACKAGE.parent).with_suffix("").parts[:-1]
    for node in _nodes(ast.parse(path.read_text(encoding="utf-8")), top_level=top_level):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = list(package[: len(package) - node.level + 1]) if node.level else []
            module = ".".join(base + ([node.module] if node.module else []))
            yield module
            yield from (f"{module}.{alias.name}" for alias in node.names)


def _reads(directory: pathlib.Path, banned: str, *, top_level: bool = False) -> list[str]:
    return sorted({f"{path.relative_to(PACKAGE)}: {name}"
                   for path in directory.rglob("*.py") for name in _imports(path, top_level=top_level)
                   if name == banned or name.startswith(banned + ".")})


def test_adapterのbootstrapは読み込むときにweb_apiを読まない():
    modules = {m["name"]: m for m in _yaml("docs/02-design/05-modules/modules.yaml")["items"]}
    assert modules["web_api"]["id"] not in modules["bootstrap"]["depends_on"]
    assert modules["bootstrap"]["id"] in modules["web_api"]["depends_on"]
    # モジュールの頭の import だけを見る。確定済みの試験が使う AdapterAssembler.assemble() は
    # FastAPI を返す約束なので、その関数の中の import が 1 か所残る(呼ぶまで読まないので輪にならない)
    assert _reads(PACKAGE / "adapter/bootstrap", "growthnow_trial.adapter.web_api", top_level=True) == []


def test_domainの業務どうしは読み合わない():
    businesses = sorted(p.name for p in (PACKAGE / "domain").iterdir()
                        if p.is_dir() and any(p.glob("*.py")))
    assert len(businesses) >= 2
    found = [line for name in businesses for other in businesses if other != name
             for line in _reads(PACKAGE / "domain" / name, f"growthnow_trial.domain.{other}")]
    assert found == []
