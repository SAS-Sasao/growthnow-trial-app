// 探して一覧を出す画面の共通の状態。条件と「探した条件とページ」は画面を移っても残し、
// 後から探した結果を、遅れて届いた前の結果で上書きしない
import { useEffect, useRef, useState } from "react";
import { useRetainedState } from "../parts/retained";
import { toHalfDate } from "../parts/returning";
import { incomplete } from "../screen/DateEntry";
import { page_for } from "../screen/ListPage";
import { ApiError } from "./api";

export interface ListSearchOptions<C, Row> {
  /** 条件を残す名前。画面ごとに変える */
  key: string;
  /** 画面の既定の条件 */
  defaults: () => C;
  /** size は、区画に入る件数で出す一覧（fitted）の 1 ページの件数 */
  fetch: (cond: C, page: number, size: number) => Promise<{ items: Row[]; total: number }>;
  /** 件数の上限超えのほかの失敗。on は、画面を開いたとき（open）か、探したとき（search）か */
  onError: (error: unknown, on: "open" | "search") => void;
  /** 探し始めるとき（開いている 1 件を閉じるなど） */
  onStart?: () => void;
  /** false の間は探さない（まだ開いていないタブ）。true になったときに 1 回目を探す */
  enabled?: boolean;
  /** 1 ページの件数を一覧の区画の高さで決める。fit（件数）が決まってから 1 回目を探す */
  fitted?: boolean;
}

/** 日付が途中までの条件があれば、探さずにその欄へ移る（条件を黙って外すと、違う一覧が出る） */
export function stopAtHalfDate(cond: unknown): boolean {
  if (!incomplete(cond)) return false;
  toHalfDate();
  return true;
}

/** 件数が決まるまでの値（PA-02 の既定） */
const FIRST_SIZE = 13;

export function useListSearch<C, Row>({
  key,
  defaults,
  fetch,
  onError,
  onStart,
  enabled = true,
  fitted = false,
}: ListSearchOptions<C, Row>) {
  const [cond, setCond] = useRetainedState<C>(`${key}-conditions`, defaults());
  const [query, setQuery] = useRetainedState(`${key}-query`, { cond: defaults(), page: 1, size: FIRST_SIZE });
  const [list, setList] = useState<{ rows: Row[]; total: number; over: boolean; unread: boolean } | null>(null);
  const [loading, setLoading] = useState(false);
  const turn = useRef(0);
  const started = useRef(false);
  /** 一覧に出している条件で読んである行（1 行目からの番号ごと）。件数を数え直したときに、読み直さずに使う */
  const read = useRef<{ cond: C; total: number; rows: Map<number, Row> } | null>(null);
  // 操作の後の読み直しが、その間に探し直した条件を戻さないように、最後に探した条件を持つ
  const latest = useRef(query);
  /** 一覧に出している条件とページ。読み込めていなければ null */
  const shown = useRef<typeof query | null>(null);
  /** 区画に入る件数。件数を替えた読み込みが失敗しても、次に読むときに使う */
  const fitting = useRef(query.size);
  /** 読み込みの失敗を知らせた後、まだ一度も読めていない */
  const told = useRef(false);

  const run = async (
    next: { cond: C; page: number; size: number },
    on: "open" | "search" | "page" | "fit" | "again" = "search",
  ): Promise<unknown> => {
    const current = ++turn.current;
    latest.current = next;
    setQuery(next);
    setLoading(true);
    onStart?.();
    try {
      const found = await fetch(next.cond, next.page, next.size);
      if (current !== turn.current) return null;
      told.current = false;
      const start = (next.page - 1) * next.size + 1;
      const kept =
        (on === "page" || on === "fit") && read.current?.cond === next.cond && read.current.total === found.total
          ? read.current.rows
          : [];
      read.current = {
        cond: next.cond,
        total: found.total,
        rows: new Map([...kept, ...found.items.map((row, i) => [start + i, row] as const)]),
      };
      shown.current = next;
      setList({ rows: found.items, total: found.total, over: false, unread: false });
      return null;
    } catch (error) {
      if (current !== turn.current) return null;
      const over = error instanceof ApiError && error.code === "RESULT_LIMIT_OVER";
      if (!over && shown.current && (on === "page" || on === "fit" || on === "again")) {
        // ページ送りと操作の後の読み直しの失敗では、出ている行とページを残す（DC-254）
        latest.current = shown.current;
        setQuery(shown.current);
      } else {
        read.current = null;
        shown.current = over ? next : null;
        setList({ rows: [], total: 0, over, unread: !over });
      }
      if (over) return null;
      // 窓の大きさを変えただけの読み直しでは、同じ失敗を繰り返し知らせない
      const repeated = on === "fit" && told.current;
      told.current = true;
      if (on !== "again" && !repeated) onError(error, on === "open" ? on : "search");
      return error;
    } finally {
      if (current === turn.current) setLoading(false);
    }
  };

  useEffect(() => {
    if (started.current || !enabled || fitted) return;
    started.current = true;
    void run(latest.current, "open");
    // 使い始めたときの 1 回だけ
  }, [enabled, fitted]);

  /** 読んである行だけで、その 1 ページを出せるなら、その行 */
  const readRows = (cond: C, page: number, size: number): Row[] | null => {
    const now = read.current;
    if (!now || now.cond !== cond) return null;
    const start = (page - 1) * size + 1;
    const rows = Array.from({ length: Math.max(0, Math.min(size, now.total - start + 1)) }, (_, i) =>
      now.rows.get(start + i),
    );
    return rows.some((row) => row === undefined) ? null : (rows as Row[]);
  };

  /**
   * 1 ページの件数が決まった・変わった。今の 1 行目が入るページを出し直す。
   * 読むたびにサーバーが参照の記録を残す一覧があるので、読んである行で足りるなら読まない（DC-251）
   */
  const fit = (size: number) => {
    fitting.current = size;
    const now = latest.current;
    if (started.current && size === now.size) return;
    const on = started.current ? "fit" : "open";
    started.current = true;
    const first = (now.page - 1) * now.size + 1;
    // 全部の件数が分かる前（画面に戻ったとき）は、残しておいたページをそのまま信じる
    const total = list && !list.over && !list.unread ? list.total : Math.max(first, now.page * size);
    const next = { ...now, size, page: page_for(first, size, total) };
    const rows = loading ? null : readRows(next.cond, next.page, size);
    if (rows === null) {
      void run(next, on);
      return;
    }
    latest.current = next;
    shown.current = next;
    setQuery(next);
    setList({ rows, total, over: false, unread: false });
  };

  /** 出しているページを、今の区画に入る件数で数え直す */
  const resized = () => {
    const now = latest.current;
    const size = fitting.current;
    return size === now.size
      ? now
      : { ...now, size, page: page_for((now.page - 1) * now.size + 1, size, list?.total || 1) };
  };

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
    /** 探したが読み込めなかった。0 件ではない */
    unread: list?.unread === true,
    /** 一度でも探し終えたか */
    found: list !== null,
    searching: loading,
    loading: loading || list === null,
    search: (next: C) => {
      if (stopAtHalfDate(next)) return;
      // 件数が決まる前に探したときも、画面を開いたときの読み込みとは数えない
      started.current = true;
      void run({ cond: next, page: 1, size: fitting.current });
    },
    goPage: (page: number) => void run({ ...latest.current, page }, "page"),
    fit,
    /** 操作の後の読み直し。読めなければ失敗を返し、知らせるのは呼んだ側（結果の窓を 1 つにするため） */
    reload: () => run(resized(), "again"),
  };
}
