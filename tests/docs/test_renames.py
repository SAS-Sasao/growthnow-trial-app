"""名前の対応表（docs/00-project/renames.yaml）の旧の名前が、名前として残っていない。

数えるのは「名前として使う所」だけである。問合せの質問・回答や遷移のきっかけの文のように、
当時の文や動作を述べる文は数えない。
`python tests/docs/test_renames.py <案件のルート>` で、ほかの版の件数も数えられる。
"""
from __future__ import annotations

import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
TREES = ("docs/01-requirements", "docs/02-design", "specs")
REF = re.compile(r"(BP-\d+)\.states\(((?:（始まり）)|[^→()]+)→([^→()]+)\)")


def renames() -> dict:
    return yaml.safe_load((ROOT / "docs/00-project/renames.yaml").read_text(encoding="utf-8"))


def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def sources(root: pathlib.Path):
    for tree in TREES:
        for f in sorted((root / tree).rglob("*.yaml")):
            text = f.read_text(encoding="utf-8")
            yield f.relative_to(root).as_posix(), text, yaml.safe_load(text)


def entities(root: pathlib.Path) -> list[dict]:
    return [yaml.safe_load(f.read_text(encoding="utf-8")) for f in sorted(root.glob("specs/design/*/entities/EN-*.yaml"))]


def state_values(root: pathlib.Path) -> list[str]:
    """状態の値（遷移の from・to、状態の並び order、enum の選択肢）に残る旧の値。"""
    old = {r["old"] for r in renames()["state_values"]}
    hits = []
    for path, text, doc in sources(root):
        for d in walk(doc):
            values = [d.get("from"), d.get("to"), *(d["order"] if isinstance(d.get("order"), list) else [])]
            hits += [f"{path}: {v}" for v in values if isinstance(v, str) and v in old]
        for body in re.findall(r"enum\(([^()]*(?:\([^()]*\))?[^()]*)\)", text):
            hits += [f"{path}: enum {v}" for v in body.split(",") if v.strip() in old]
    return hits


def state_refs(root: pathlib.Path) -> tuple[int, list[str]]:
    """遷移の指し先 BP-NN.states(前→後) のうち、今の遷移の表に無いもの。"""
    docs = list(sources(root))
    transitions = {}
    for _, _, doc in docs:
        for d in walk(doc):
            if str(d.get("id", "")).startswith("BP-") and isinstance(d.get("states"), dict):
                transitions[d["id"]] = {(t["from"], t["to"]) for t in d["states"]["transitions"]}
    total, hits = 0, []
    for path, text, _ in docs:
        for bp, a, b in REF.findall(text):
            total += 1
            if (a, b) not in transitions.get(bp, set()):
                hits.append(f"{path}: {bp}.states({a}→{b})")
    return total, hits


def table_names(root: pathlib.Path) -> list[str]:
    """表の物理名として残る旧の名前（エンティティ定義・DDL・手元の投入の SQL）。"""
    old = {r["old_table"] for r in renames()["tables"]}
    old |= {f"{name}_history" for name in old}
    hits = [f"{e['id']}: {e['table']}" for e in entities(root) if e.get("table") in old]
    for f in [root / "db/schema.sql", *sorted((root / "docker").glob("*.sql"))]:
        names = re.findall(r"\b(?:CREATE TABLE|REFERENCES|INSERT INTO|FROM|JOIN|UPDATE)\s+(\w+)", f.read_text(encoding="utf-8"))
        hits += [f"{f.relative_to(root).as_posix()}: {n}" for n in names if n in old]
    return hits


def logical_names(root: pathlib.Path) -> list[str]:
    """論理名が変わったエンティティを、旧の名前で指している所（エンティティ名と「名前.属性」）。"""
    changed = {r["entity"]: r for r in renames()["tables"] if r["old_name"] != r["new_name"]}
    old = {r["old_name"] for r in changed.values()}
    hits = [f"{e['id']}: {e['name']}" for e in entities(root) if e["name"] in old]
    patterns = []
    for e in entities(root):
        if e["id"] in changed:
            attrs = "|".join(re.escape(a["name"]) for a in e["attributes"])
            patterns.append(re.compile(rf"(?<![一-龯ァ-ヶー]){changed[e['id']]['old_name']}\.(?:{attrs})"))
    for path, text, doc in sources(root):
        hits += [f"{path}: {m}" for p in patterns for m in p.findall(text)]
        hits += [f"{path}: entity {d['entity']}" for d in walk(doc) if d.get("entity") in old]
    return hits


def test_state_values_use_new_names() -> None:
    assert state_values(ROOT) == []


def test_state_refs_point_to_existing_transitions() -> None:
    total, hits = state_refs(ROOT)
    assert total > 0
    assert hits == []


def test_tables_use_new_names() -> None:
    assert table_names(ROOT) == []


def test_logical_names_use_new_names() -> None:
    assert logical_names(ROOT) == []


if __name__ == "__main__":
    target = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT
    total, broken = state_refs(target)
    print(f"状態の値 {len(state_values(target))} / 遷移の指し先の切れ {len(broken)}（指し先 {total}） / "
          f"表の物理名 {len(table_names(target))} / 論理名 {len(logical_names(target))}")
