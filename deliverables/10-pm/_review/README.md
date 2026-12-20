# 客先のレビュー指摘表（DOC-P15）

この下は、生成器と取込の道具（`tools/review_sheet.py`）が置くフォルダである。人はここを直さない。

| 置き場所 | 中身 |
|---|---|
| `雛形/` | **空の雛形**（成果物ごと）。`render.py` が無いときだけ作る。これを共有の場（SharePoint 等）に置いて客先と回す |
| `取り込んだ台帳/` | 共有の場から落として取り込んだ、成果物ごとに最新の台帳（`review_sheet.py import --apply` が置く） |
| `DOC-P15_レビュー指摘の集計.xlsx` | 全成果物を並べた集計。取り込むたびに作り直す |

**実際の台帳は共有の場で回す。** ここの雛形に指摘を書いても、どこにも反映されない。

取り込むとき:

1. 共有の場から台帳（成果物ごとの xlsx）を落とし、`deliverables/_incoming/review/` に置く
2. `uv run python tools/review_sheet.py check` で確認する（欠け・閉じ方・回答の遅れ・列のずれ など）
3. `uv run python tools/review_sheet.py import` で案を見る（集計・WBS の案・対応が要る修正依頼）
4. `uv run python tools/review_sheet.py import --apply` で取り込む（置いた台帳は `deliverables/_incoming/done/{日時}/review/` に移る）
