// 探して一覧を出す画面の共通の状態。条件と「探した条件とページ」は画面を移っても残し、
// 後から探した結果を、遅れて届いた前の結果で上書きしない
import { useEffect, useRef, useState } from "react";
import { useRetainedState } from "../parts/retained";
import { ApiError } from "./api";

export interface ListSearchOptions<C, Row> {
  /** 条件を残す名前。画面ごとに変える */
  key: string;
  /** 画面の既定の条件 */
  defaults: () => C;
  fetch: (cond: C, page: number) => Promise<{ items: Row[]; total: number }>;
  /** 件数の上限超えのほかの失敗。on は、画面を開いたとき（open）か、探したとき（search）か */
  onError: (error: unknown, on: "open" | "search") => void;
  /** 探し始めるとき（開いている 1 件を閉じるなど） */
  onStart?: () => void;
  /** false の間は探さない（まだ開いていないタブ）。true になったときに 1 回目を探す */
  enabled?: boolean;
}

export function useListSearch<C, Row>({ key, defaults, fetch, onError, onStart, enabled = true }: ListSearchOptions<C, Row>) {
  const [cond, setCond] = useRetainedState<C>(`${key}-conditions`, defaults());
  const [query, setQuery] = useRetainedState(`${key}-query`, { cond: defaults(), page: 1 });
  const [list, setList] = useState<{ rows: Row[]; total: number; over: boolean } | null>(null);
  const [loading, setLoading] = useState(false);
  const turn = useRef(0);
  const started = useRef(false);
  // 操作の後の読み直しが、その間に探し直した条件を戻さないように、最後に探した条件を持つ
  const latest = useRef(query);

  const run = async (next: { cond: C; page: number }, on: "open" | "search" = "search") => {
    const current = ++turn.current;
    latest.current = next;
    setQuery(next);
    setLoading(true);
    onStart?.();
    try {
      const found = await fetch(next.cond, next.page);
      if (current === turn.current) setList({ rows: found.items, total: found.total, over: false });
    } catch (error) {
      if (current !== turn.current) return;
      const over = error instanceof ApiError && error.code === "RESULT_LIMIT_OVER";
      setList({ rows: [], total: 0, over });
      if (!over) onError(error, on);
    } finally {
      if (current === turn.current) setLoading(false);
    }
  };

  useEffect(() => {
    if (started.current || !enabled) return;
    started.current = true;
    void run(latest.current, "open");
    // 使い始めたときの 1 回だけ
  }, [enabled]);

  return {
    /** 検索の欄に入れている条件 */
    cond,
    setCond,
    clear: () => setCond(defaults()),
    /** 一覧に出している条件とページ */
    query,
    rows: list?.rows ?? [],
    total: list?.total ?? 0,
    over: list?.over === true,
    /** 一度でも探し終えたか */
    found: list !== null,
    searching: loading,
    loading: loading || list === null,
    search: (next: C) => void run({ cond: next, page: 1 }),
    goPage: (page: number) => void run({ cond: latest.current.cond, page }),
    reload: () => run(latest.current),
  };
}
