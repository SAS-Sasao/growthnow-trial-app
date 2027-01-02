// PA-02 一覧の表
import {
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type CSSProperties,
  type KeyboardEvent,
  type PointerEvent,
  type ReactNode,
} from "react";
import { EMPTY, formatQuantity } from "../format";
import { message } from "../messages";
import { page_for, size as sizeOf } from "../screen/ListPage";
import { SYMBOLS } from "../symbols";
import styles from "./DataTable.module.css";
import { isComposing } from "./ime";
import { TableSkeleton } from "./Loading";
import { Message } from "./Message";
import { useReturnRow } from "./returnRow";
import { useWorking } from "./working";

interface ColumnBase<Row> {
  key: string;
  header: string;
  render: (row: Row) => ReactNode;
  /** 数値と金額は "end"（右に寄せ、番号の書体になる） */
  align?: "start" | "end";
  /** 番号とコードの列（左に寄せたまま番号の書体） */
  mono?: boolean;
  /** 初めの列の幅。社内の画面の字の大きさでの値で、字の大きさに合わせて伸び縮みする */
  width?: number;
  /** 狭い幅で表を横に送るとき左に固定する列（番号・名前）。どの列にも無ければ先頭の列 */
  pinned?: boolean;
  /** fit のとき、ほかの列を width の幅に保ち、この列だけを区画の幅に合わせて伸び縮みさせる。どの列にも無ければ、全部の列を同じ割合で伸び縮みさせる */
  stretch?: boolean;
}

/** 表の中で並べ替える列。並べ替えてよい列（sortable）は比べ方が要る */
export type Column<Row> = ColumnBase<Row> &
  (
    | { sortable?: false; compare?: (a: Row, b: Row) => number }
    | { sortable: true; compare: (a: Row, b: Row) => number }
  );

/** 呼び出し側（API）で並べ替える表の列。onSortChange と組で使う */
export type RemoteColumn<Row> = ColumnBase<Row> & { sortable?: boolean; compare?: (a: Row, b: Row) => number };

export interface SortState {
  key: string;
  direction: "ascending" | "descending";
}

/** 全件を渡して表の中でページを切る */
type AllRows = {
  total?: never;
  page?: never;
  unread?: never;
  onPageChange?: never;
  /** 値が変わったら 1 頁目に戻る（探し直すたびに変える） */
  resetKey?: string | number;
  onSizeChange?: never;
};

/** 呼び出し側がページを切る。rows は今のページの行。探し直したら呼び出し側が page を 1 にする */
type PagedRows = {
  total: number;
  page: number;
  /** 探したが読み込めなかった。0 件とは言わない */
  unread: boolean;
  onPageChange: (page: number) => void;
  resetKey?: never;
  /** fit のとき、区画に入る件数が決まったときと変わったときに呼ぶ。呼び出し側は pageSize を替え、今の 1 行目が入るページを出す */
  onSizeChange?: (size: number) => void;
};

type Sorting<Row> = {
  columns: readonly RemoteColumn<Row>[];
  sort: SortState | null;
  onSortChange: (sort: SortState) => void;
};

type Mode<Row> =
  | (AllRows & { columns: readonly Column<Row>[]; sort?: never; onSortChange?: never })
  | (AllRows & Sorting<Row>)
  | (PagedRows & Sorting<Row>)
  | (PagedRows & { columns: readonly (ColumnBase<Row> & { sortable?: false })[]; sort?: never; onSortChange?: never });

/** 一覧が出せる件数の上限（これを超えたら条件を絞る） */
export const LIST_LIMIT = 1000;

/** 行を選ぶ指定は組で渡す */
type Selection<Row> =
  | {
      selection: "single" | "multiple";
      selectedKeys: readonly string[];
      onSelectionChange: (keys: string[]) => void;
      /** 選べない行は false か、理由の文を返す */
      isRowSelectable?: (row: Row) => boolean | string;
    }
  | { selection?: never; selectedKeys?: never; onSelectionChange?: never; isRowSelectable?: never };

export type DataTableProps<Row> = Mode<Row> &
  Selection<Row> & {
    /** 表の名前（読み上げに使う） */
    caption: string;
    /** 共通メッセージに差し込む対象の名前（受注など） */
    subject: string;
    rows: readonly Row[];
    rowKey: (row: Row) => string;
    pageSize?: number;
    max?: number;
    /** 行を押したとき・Enter を押したとき（選ぶ欄を押したときは呼ばない） */
    onActivate?: (row: Row) => void;
    loading?: boolean;
    /** API が上限超えを返したとき */
    overLimit?: boolean;
    /** 上限超えの扱い。"hide" は行を出さない（既定）、"rows" は上限までの行と注意を並べる */
    overLimitMode?: "hide" | "rows";
    /** 上限超えの知らせの文の差し替え */
    limitText?: string;
    /** 区画の高さの全部を使い、入る件数だけを 1 ページに出す。列も区画の幅に収める（高さの決まった区画に置く） */
    fit?: boolean;
    /** 区画の高さの全部を使い、ページに分けずに全部の行を表の中で送る（1 件の中の明細の表）。文字を渡すと、件数の後に添える */
    scroll?: boolean | string;
    /** 行を開いて別の画面へ移る一覧で、開いた行を覚える名前。戻ったときにその行を選ぶ（一覧ごとに変える） */
    returnKey?: string;
  };

// 列の幅は「パソコンの字（14）のときの値」で持ち、実際の幅は字の大きさに掛けて出す
const BASE_FONT = 14;
const DEFAULT_WIDTH = 160;
const MIN_WIDTH = 64;
const STEP = 16;
/** 携帯の幅。画面を縦に送るので、区画の高さから件数を決めない */
const NARROW = "(max-width: 720px)";
const NARROW_SIZE = 13;
const scaleOf = (element: Element) => parseFloat(getComputedStyle(element).fontSize) / BASE_FONT;
const SORT_MARKS = { ascending: ` ${SYMBOLS.昇順}`, descending: ` ${SYMBOLS.降順}` } as const;

export function DataTable<Row>(props: DataTableProps<Row>) {
  const {
    caption,
    subject,
    rows,
    rowKey,
    pageSize = 13,
    max = LIST_LIMIT,
    total,
    page,
    unread = false,
    onPageChange,
    resetKey,
    sort,
    onSortChange,
    selection,
    selectedKeys = [],
    onSelectionChange,
    isRowSelectable,
    onActivate,
    loading = false,
    overLimit = false,
    overLimitMode = "hide",
    limitText,
    fit = false,
    scroll = false,
    onSizeChange,
    returnKey,
  } = props;
  const columns: readonly RemoteColumn<Row>[] = props.columns;
  const uid = useId();
  const { busy } = useWorking();
  const root = useRef<HTMLDivElement>(null);
  const body = useRef<HTMLTableSectionElement>(null);
  const refocus = useRef(false);
  const [opened, setOpened, forgetOpened] = useReturnRow(returnKey);
  /** 戻ったときに選んだ行。別の行を開くまで印を付けておく */
  const [returned, setReturned] = useState<string | null>(null);
  /** 区画に入る件数。測るまでと、fit でないときは null */
  const [fitted, setFitted] = useState<number | null>(null);
  const [widths, setWidths] = useState<Record<string, number>>({});
  const [paging, setPaging] = useState({ resetKey, page: 1 });
  const [ownSort, setOwnSort] = useState<SortState | null>(null);
  if (paging.resetKey !== resetKey) setPaging({ resetKey, page: 1 });
  const ownPage = paging.resetKey === resetKey ? paging.page : 1;

  const found = total ?? rows.length;
  const over = overLimit || found > max;
  const hidden = over && overLimitMode === "hide";
  const count = Math.min(found, max);
  const showTable = !loading && !hidden && count > 0;

  const activeSort = sort === undefined ? ownSort : sort;
  const perPage = scroll ? Math.max(1, count) : onPageChange ? pageSize : (fitted ?? pageSize);
  const pages = Math.max(1, Math.ceil(count / perPage));
  const current = Math.min(page ?? ownPage, pages);

  let shown: readonly Row[] = over && !onPageChange ? rows.slice(0, max) : rows;
  if (!onPageChange) {
    const compare = !onSortChange && activeSort ? columns.find((c) => c.key === activeSort.key)?.compare : undefined;
    if (compare) {
      const sign = activeSort?.direction === "descending" ? -1 : 1;
      shown = [...shown].sort((a, b) => sign * compare(a, b));
    }
    shown = shown.slice((current - 1) * perPage, current * perPage);
  }

  // 窓の大きさが変わったときと「ほかの条件」を開いたときに、件数を数え直す
  const resized = useRef<(next: number) => void>(() => {});
  resized.current = (next) => {
    if (next === fitted) return;
    setFitted(next);
    if (onPageChange) onSizeChange?.(next);
    else setPaging({ resetKey, page: page_for((current - 1) * perPage + 1, next, count) });
  };
  useLayoutEffect(() => {
    const area = root.current;
    if (!fit || !area) return;
    const narrow = window.matchMedia(NARROW);
    const measure = () => resized.current(narrow.matches ? NARROW_SIZE : sizeOf(area.clientHeight));
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(area);
    narrow.addEventListener("change", measure);
    return () => {
      observer.disconnect();
      narrow.removeEventListener("change", measure);
    };
  }, [fit]);

  const goTo = (next: number) => {
    setPaging({ resetKey, page: next });
    onPageChange?.(next);
  };
  const toggleSort = (key: string) => {
    const next: SortState = {
      key,
      direction: activeSort?.key === key && activeSort.direction === "ascending" ? "descending" : "ascending",
    };
    setOwnSort(next);
    onSortChange?.(next);
    goTo(1);
  };

  const widthOf = (column: RemoteColumn<Row>) => widths[column.key] ?? column.width ?? DEFAULT_WIDTH;
  // 区画の幅に収めている列は、初めて幅を変えるときに、今の見えている幅を覚えてから変える
  const freeze = (from: Element): Record<string, number> => {
    if (!(fit || scroll) || Object.keys(widths).length > 0) return {};
    const cells = [...(from.closest("tr")?.cells ?? [])].slice(multiple ? 1 : 0);
    return Object.fromEntries(
      columns.map((c, i) => [c.key, Math.round((cells[i]?.offsetWidth ?? DEFAULT_WIDTH) / scaleOf(from))]),
    );
  };
  const resize = (key: string, width: number, frozen: Record<string, number> = {}) =>
    setWidths((w) => ({ ...frozen, ...w, [key]: Math.max(MIN_WIDTH, Math.round(width)) }));
  const startDrag = (column: RemoteColumn<Row>, event: PointerEvent<HTMLSpanElement>) => {
    const handle = event.currentTarget;
    const startX = event.clientX;
    const frozen = freeze(handle);
    const startWidth = frozen[column.key] ?? widthOf(column);
    handle.setPointerCapture(event.pointerId);
    const scale = scaleOf(handle);
    const move = (e: globalThis.PointerEvent) => resize(column.key, startWidth + (e.clientX - startX) / scale, frozen);
    const end = () => {
      handle.removeEventListener("pointermove", move);
      handle.removeEventListener("lostpointercapture", end);
    };
    handle.addEventListener("pointermove", move);
    handle.addEventListener("lostpointercapture", end);
  };

  /** 選べるなら null、選べないなら理由（理由が無ければ空） */
  const blockedReason = (row: Row): string | null => {
    const result = isRowSelectable?.(row) ?? true;
    return result === true ? null : result || "";
  };
  const multiple = selection === "multiple";
  const toggle = (row: Row) => {
    if (busy || blockedReason(row) !== null) return;
    const key = rowKey(row);
    onSelectionChange?.(selectedKeys.includes(key) ? selectedKeys.filter((k) => k !== key) : [...selectedKeys, key]);
  };
  const activate = (row: Row) => {
    if (busy) return;
    if (multiple) toggle(row);
    else if (selection === "single") {
      if (blockedReason(row) !== null) return;
      onSelectionChange?.([rowKey(row)]);
    }
    if (returnKey !== undefined) setOpened(rowKey(row));
    onActivate?.(row);
  };

  const onRowKeyDown = (row: Row, event: KeyboardEvent<HTMLTableRowElement>) => {
    if (event.target !== event.currentTarget || event.ctrlKey || event.metaKey || isComposing(event)) return;
    if (event.key === "Enter") {
      event.preventDefault();
      activate(row);
    } else if (event.key === " " && selection) {
      event.preventDefault();
      if (multiple) toggle(row);
      else activate(row);
    } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      const sibling =
        event.key === "ArrowDown" ? event.currentTarget.nextElementSibling : event.currentTarget.previousElementSibling;
      if (sibling instanceof HTMLElement) {
        event.preventDefault();
        sibling.focus();
      }
    } else if (event.key === "PageDown" || event.key === "PageUp") {
      event.preventDefault();
      const next = current + (event.key === "PageDown" ? 1 : -1);
      if (next < 1 || next > pages) return;
      refocus.current = true;
      goTo(next);
    }
  };
  // キーでページを送ったら、出てきたページの 1 行目へ移る
  const first = shown[0];
  const firstKey = showTable && first !== undefined ? rowKey(first) : null;
  useEffect(() => {
    if (!refocus.current || firstKey === null) return;
    refocus.current = false;
    body.current?.rows[0]?.focus();
  }, [firstKey]);

  // 開いた画面から戻ったら、開いていた行へ 1 回だけ移る。読み込みの間に選んだ所（欄・窓のボタン）からは動かさない
  useEffect(() => {
    if (!showTable || opened === null) return;
    forgetOpened();
    if (document.activeElement !== document.body) return;
    const row = [...(body.current?.rows ?? [])].find((each) => each.dataset.rowKey === opened);
    if (!row) return;
    row.focus();
    setReturned(opened);
  }, [showTable]);

  // 幅を変えるまでは、列を区画の幅の割合で分けて横に送らない
  const filling = fit || Boolean(scroll);
  const within = filling && Object.keys(widths).length === 0;
  const stretched = within && columns.some((column) => column.stretch);
  const totalWidth = columns.reduce((sum, column) => sum + widthOf(column), 0);
  const from = (current - 1) * perPage + 1;

  const pinnedKey = (columns.find((c) => c.pinned) ?? columns[0])?.key;
  const cellClass = (column: RemoteColumn<Row>, font?: string) =>
    [column.align === "end" ? styles.end : font, column.key === pinnedKey ? styles.pinned : ""]
      .filter(Boolean)
      .join(" ") || undefined;

  const actionable = selection !== undefined || onActivate !== undefined;
  const pageKeys = shown.filter((row) => blockedReason(row) === null).map(rowKey);
  const allChecked = pageKeys.length > 0 && pageKeys.every((k) => selectedKeys.includes(k));

  return (
    <div ref={root} className={filling ? `${styles.root} ${styles.fit}` : styles.root}>
      {/* 上限超えは、ほかの注意と同じ見た目の知らせ（読み上げの領域は Message が持つ） */}
      {over && !loading && (
        <div className={styles.caution}>
          <Message kind="注意" text={limitText ?? message("MSG-C08", { 対象: subject, 上限: max }).text} />
        </div>
      )}
      {loading && <TableSkeleton columns={columns.length} label="" />}
      {showTable && (
        <div className={styles.frame}>
          <table
            className={styles.table}
            data-multiple={multiple || undefined}
            data-within={stretched ? "stretch" : within ? "share" : undefined}
            style={{ "--表の幅": totalWidth / BASE_FONT } as CSSProperties}
          >
            <caption className={styles.hidden}>{caption}</caption>
            <colgroup>
              {multiple && <col className={styles.checkColumn} />}
              {columns.map((column) => (
                <col
                  key={column.key}
                  className={stretched && column.stretch ? undefined : styles.column}
                  style={
                    {
                      "--幅": widthOf(column) / BASE_FONT,
                      "--割合": `${(widthOf(column) / totalWidth) * 100}%`,
                    } as CSSProperties
                  }
                />
              ))}
            </colgroup>
            <thead>
              <tr>
                {multiple && (
                  <th scope="col" className={styles.checkCell}>
                    <label className={styles.check}>
                      <input
                        type="checkbox"
                        checked={allChecked}
                        disabled={pageKeys.length === 0}
                        aria-label="このページの行をすべて選ぶ"
                        onChange={() =>
                          !busy &&
                          onSelectionChange?.(
                            allChecked
                              ? selectedKeys.filter((k) => !pageKeys.includes(k))
                              : [...new Set([...selectedKeys, ...pageKeys])],
                          )
                        }
                      />
                    </label>
                  </th>
                )}
                {columns.map((column) => {
                  const direction = activeSort?.key === column.key ? activeSort.direction : undefined;
                  return (
                    <th
                      key={column.key}
                      scope="col"
                      aria-sort={column.sortable ? (direction ?? "none") : undefined}
                      className={cellClass(column)}
                    >
                      {column.sortable ? (
                        <button type="button" className={styles.sort} onClick={() => toggleSort(column.key)}>
                          {column.header}
                          <span aria-hidden="true">{direction ? SORT_MARKS[direction] : " ◇"}</span>
                        </button>
                      ) : (
                        column.header
                      )}
                      <span
                        className={styles.handle}
                        role="separator"
                        aria-orientation="vertical"
                        aria-label={`${column.header}の列の幅`}
                        aria-valuenow={widthOf(column)}
                        aria-valuemin={MIN_WIDTH}
                        tabIndex={0}
                        onPointerDown={(e) => startDrag(column, e)}
                        onKeyDown={(e) => {
                          if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
                          e.preventDefault();
                          const frozen = freeze(e.currentTarget);
                          resize(
                            column.key,
                            (frozen[column.key] ?? widthOf(column)) + (e.key === "ArrowRight" ? STEP : -STEP),
                            frozen,
                          );
                        }}
                      />
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody ref={body}>
              {shown.map((row) => {
                const key = rowKey(row);
                // 入り切らない文字は末尾を省くので、全部の文字を吹き出しで見せる
                const cells = columns.map((column) => ({ column, content: column.render(row) ?? EMPTY }));
                const selected = selectedKeys.includes(key);
                const reason = selection ? blockedReason(row) : null;
                const reasonId = reason ? `${uid}-reason-${key}` : undefined;
                return (
                  <tr
                    key={key}
                    data-row-key={key}
                    tabIndex={actionable ? 0 : undefined}
                    aria-selected={selection ? selected : undefined}
                    aria-current={key === returned || undefined}
                    aria-describedby={reasonId}
                    className={actionable ? styles.actionable : undefined}
                    onClick={
                      actionable
                        ? (e) => {
                            e.currentTarget.focus();
                            activate(row);
                          }
                        : undefined
                    }
                    onKeyDown={actionable ? (e) => onRowKeyDown(row, e) : undefined}
                  >
                    {multiple && (
                      <td onClick={(e) => e.stopPropagation()}>
                        <label className={styles.check}>
                          <input
                            type="checkbox"
                            checked={selected}
                            disabled={reason !== null}
                            aria-label={`${key} を選ぶ`}
                            aria-describedby={reasonId}
                            onChange={() => toggle(row)}
                          />
                        </label>
                      </td>
                    )}
                    {cells.map(({ column, content }, index) => (
                      <td
                        key={column.key}
                        title={typeof content === "string" ? content : undefined}
                        className={cellClass(column, column.mono ? styles.mono : "")}
                      >
                        {index === 0 && selected && <span className="ui-visually-hidden">選択中</span>}
                        {content}
                        {index === 0 && reason && (
                          <span id={reasonId} className={styles.reason}>
                            {reason}
                          </span>
                        )}
                      </td>
                    ))}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {/* 読み込み中・件数・0 件は、ずっと在るこの 1 つの領域の文を差し替えて伝える */}
      <div className={showTable ? styles.pager : undefined}>
        <div role="status" className={showTable ? styles.count : loading || over ? undefined : styles.empty}>
          {loading ? (
            <span className="ui-visually-hidden">読み込み中</span>
          ) : (
            <>
              {showTable && (
                <p>
                  {scroll ? (
                    `全 ${formatQuantity(count, " 件")}${typeof scroll === "string" ? `（${scroll}）` : ""}`
                  ) : (
                    <>
                      {formatQuantity(count, "件")}のうち {formatQuantity(from, "")}〜
                      {formatQuantity(Math.min(count, from + shown.length - 1), "件目")}
                    </>
                  )}
                </p>
              )}
              {!over && count === 0 && (
                <p>{unread ? message("MSG-C27").text : message("MSG-C10", { 対象: subject }).text}</p>
              )}
            </>
          )}
        </div>
        {showTable && !scroll && (
          <>
            <span>
              {current} / {pages}ページ
            </span>
            <button type="button" aria-disabled={current <= 1} onClick={() => current > 1 && goTo(current - 1)}>
              前へ
            </button>
            <button type="button" aria-disabled={current >= pages} onClick={() => current < pages && goTo(current + 1)}>
              次へ
            </button>
          </>
        )}
      </div>
    </div>
  );
}
