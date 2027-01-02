"""結合テスト成績書を、証跡の道具（evidence_book.py）で作る。未実施と保留の備考に、読んで分かる理由を足す。

    EVIDENCE_TOOLS=<証跡の道具のフォルダ> python docker/evidence_books.py it      # 引数は evidence_book.py と同じ

- 未実施・途中までの理由: tests/e2e/evidence-reasons.yaml（パターンの番号 → 理由）
- 保留の理由: 期待値が待っている問合せの要点（docs/01-requirements/shared/inquiries.yaml の summary）
"""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS = pathlib.Path(os.environ.get("EVIDENCE_TOOLS", ROOT / "tools"))


def _yaml(path: str):
    import yaml

    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))


def reasons() -> dict[str, str]:
    return _yaml("tests/e2e/evidence-reasons.yaml")


def questions() -> dict[str, str]:
    return {i["id"]: i.get("summary") or i.get("question") or "" for i in _yaml("docs/01-requirements/shared/inquiries.yaml")["items"]}


def with_reason(it: str, pattern: str, verdict: str, note: str, pending: list[str], why: dict, asked: dict) -> str:
    """備考の文に理由を足す。判定は変えない。"""
    more = [f"{q}: {asked[q]}" for q in pending if verdict == "保留" and asked.get(q)]
    reason = why.get(f"{it} {pattern}")
    if reason and verdict in ("未実施", "保留"):
        more.insert(0, f"理由: {reason}")
    return "。".join(x.rstrip("。") for x in [note, *more] if x)


def main() -> int:
    sys.path.insert(0, str(TOOLS))
    import evidence_book as book

    results, why, asked = book.results, reasons(), questions()

    def noted(root, spec, runs, found=None):
        out = results(root, spec, runs, found)
        for item in spec:
            for p in item["patterns"]:
                r, pending = out[(item["id"], p["id"])], p.get("pending") or []
                r["note"] = with_reason(item["id"], p["id"], r["verdict"], r["note"], [pending] if isinstance(pending, str) else pending, why, asked)
        return out

    book.results = noted
    return book.main([*sys.argv[1:], "--root", str(ROOT)])


if __name__ == "__main__":
    sys.exit(main())
