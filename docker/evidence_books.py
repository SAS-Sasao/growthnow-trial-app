"""結合テスト成績書を、証跡の道具（evidence_book.py）で作る。保留の備考に問合せの要点を、実施した物に期待値との違いを足す。

    EVIDENCE_TOOLS=<証跡の道具のフォルダ> python docker/evidence_books.py it      # 引数は evidence_book.py と同じ

- 未実施・途中までの理由: docs/00-project/test-results.yaml の not_run。備考には証跡の道具が足す。ここでは書き漏れと、もう要らない行を知らせる
- 期待値の字と実際が違う所: tests/e2e/evidence-differences.yaml（実施した物だけに出す。判定は変えない）
- 保留の理由: 期待値が待っている問合せの要点（docs/01-requirements/shared/inquiries.yaml の summary）
"""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
REASONS = "docs/00-project/test-results.yaml"
TOOLS = pathlib.Path(os.environ.get("EVIDENCE_TOOLS", ROOT / "tools"))


def _yaml(path: str):
    import yaml

    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))


def reasons() -> dict[str, str]:
    return {r["id"]: r["reason"] for r in _yaml(REASONS)["not_run"]}


def differences() -> dict[str, str]:
    return _yaml("tests/e2e/evidence-differences.yaml")


def questions() -> dict[str, str]:
    return {i["id"]: i.get("summary") or i.get("question") or "" for i in _yaml("docs/01-requirements/shared/inquiries.yaml")["items"]}


def with_reason(it: str, pattern: str, verdict: str, note: str, pending: list[str], asked: dict, differs: dict | None = None) -> str:
    """備考の文に、問合せの要点と期待値との違いを足す。判定は変えない。"""
    more = [f"{q}: {asked[q]}" for q in pending if verdict == "保留" and asked.get(q)]
    if verdict != "未実施" and (differ := (differs or {}).get(f"{it} {pattern}")):
        more.append(f"期待値との違い: {differ}")
    return "。".join(x.rstrip("。") for x in [note, *more] if x)


def unmatched(results: dict, why: dict) -> tuple[list[str], list[str]]:
    """記録のあるシナリオの中で (理由の無い未実施・途中まで, もう要らない理由)。"""
    taken = {it for (it, _), r in results.items() if r["verdict"] != "未実施" or r.get("runs")}
    gap = {f"{it} {p}" for (it, p), r in results.items() if it in taken and (r["verdict"] == "未実施" or "記録が無い" in r["note"])}
    return ([f"{it} {p}" for it, p in results if f"{it} {p}" in gap and f"{it} {p}" not in why],
            [k for k in why if k.split(" ")[0] in taken and k not in gap])


def main() -> int:
    sys.path.insert(0, str(TOOLS))
    import evidence_book as book

    results, why, asked, differs = book.results, reasons(), questions(), differences()
    wrong: dict[str, None] = {}

    def noted(root, spec, runs, found=None):
        out = results(root, spec, runs, found)
        lacking, stale = unmatched(out, why)
        wrong.update(dict.fromkeys([f"{k}: 理由が無い" for k in lacking] + [f"{k}: 実施できているので理由の行を消す" for k in stale]))
        for item in spec:
            for p in item["patterns"]:
                r, pending = out[(item["id"], p["id"])], p.get("pending") or []
                r["note"] = with_reason(item["id"], p["id"], r["verdict"], r["note"], [pending] if isinstance(pending, str) else pending, asked, differs)
        return out

    book.results = noted
    code = book.main([*sys.argv[1:], "--root", str(ROOT)])
    for line in wrong:
        print(f"[誤り] {REASONS} の not_run: {line}")
    return code or int(bool(wrong))


if __name__ == "__main__":
    sys.exit(main())
