// PA-04 明細の入力の表
import { useEffect, useId, useRef, type KeyboardEvent, type ReactNode } from "react";
import { FieldError } from "./FieldError";
import { isComposing } from "./ime";
import styles from "./LinesTable.module.css";
import { ToneMark } from "./StatusMark";

/** 欄の部品に広げて渡す属性（欄の名前と、誤りの結び付け） */
export interface LineInputProps {
  "aria-label": string;
  "aria-invalid"?: true;
  "aria-describedby"?: string;
}

export interface LineColumn<Row> {
  key: string;
  header: string;
  align?: "start" | "end";
  render: (row: Row, index: number, inputProps: LineInputProps) => ReactNode;
}

export interface LineResult {
  tone: "ok" | "warning" | "error";
  text: string;
  /** 列の key ごとの欄の誤り */
  errors?: Readonly<Record<string, string>>;
}

export interface LinesTableProps<Row> {
  caption: string;
  columns: readonly LineColumn<Row>[];
  rows: readonly Row[];
  rowKey: (row: Row) => string;
  onAddRow: () => void;
  onRemoveRow: (index: number) => void;
  maxRows: number;
  /** 行ごとの確認の結果と印 */
  rowResult?: (row: Row, index: number) => LineResult | null;
  /** 合計の行。列の key ごとの値 */
  totals?: Readonly<Record<string, ReactNode>>;
}

const TONES = { ok: "完了", warning: "注意", error: "エラー" } as const;
const FIELD = "input:not([type=hidden]):not([disabled]), select:not([disabled]), textarea:not([disabled])";

export function LinesTable<Row>({ caption, columns, rows, rowKey, onAddRow, onRemoveRow, maxRows, rowResult, totals }: LinesTableProps<Row>) {
  const id = useId();
  const body = useRef<HTMLTableSectionElement>(null);
  const pending = useRef<number | null>(null);
  const full = rows.length >= maxRows;

  const focusCell = (row: number, column: number): boolean => {
    const field = body.current?.rows[row]?.cells[column]?.querySelector<HTMLElement>(FIELD);
    field?.focus();
    return Boolean(field);
  };

  // 足した行へ焦点を移す（行が増えた後）
  useEffect(() => {
    if (pending.current !== null && rows.length > 0) {
      focusCell(rows.length - 1, pending.current);
      pending.current = null;
    }
  }, [rows.length]);

  const add = (column: number) => {
    if (full) return;
    pending.current = column;
    onAddRow();
  };

  const onKeyDown = (event: KeyboardEvent<HTMLTableSectionElement>) => {
    const target = event.target;
    const modified = event.ctrlKey || event.metaKey || event.altKey || event.shiftKey;
    // 選択の欄・複数行の欄・ボタンはそのままの動き
    if (modified || isComposing(event) || !(target instanceof HTMLInputElement)) return;
    const cell = target.closest("td");
    const row = cell?.parentElement;
    if (!cell || !(row instanceof HTMLTableRowElement)) return;
    const r = row.sectionRowIndex;
    const c = cell.cellIndex;

    if (event.key === "Enter") {
      // コードの欄が名前を引いた（既定の動きを止めた）ときも、行は進める
      event.preventDefault();
      if (r === rows.length - 1) add(c);
      else focusCell(r + 1, c);
      return;
    }
    if (event.defaultPrevented) return;
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      if (target.type === "date") return;
      event.preventDefault();
      focusCell(r + (event.key === "ArrowDown" ? 1 : -1), c);
    } else if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      // 文字の欄は、端まで来たら隣の欄へ
      if (target.selectionStart === null) return;
      const edge = event.key === "ArrowLeft" ? 0 : target.value.length;
      if (target.selectionStart !== edge || target.selectionEnd !== edge) return;
      const step = event.key === "ArrowLeft" ? -1 : 1;
      for (let next = c + step; next >= 0 && next < row.cells.length; next += step) {
        if (focusCell(r, next)) {
          event.preventDefault();
          return;
        }
      }
    }
  };

  return (
    <div className={styles.root}>
      <div className={styles.frame}>
        <table className={styles.table}>
          <caption className={styles.hidden}>{caption}</caption>
          <thead>
            <tr>
              <th scope="col">行</th>
              {columns.map((column) => (
                <th key={column.key} scope="col" className={column.align === "end" ? styles.end : undefined}>
                  {column.header}
                </th>
              ))}
              {rowResult && <th scope="col">確認の結果</th>}
              <th scope="col">操作</th>
            </tr>
          </thead>
          <tbody ref={body} onKeyDown={onKeyDown}>
            {rows.map((row, index) => {
              const result = rowResult?.(row, index);
              return (
                <tr key={rowKey(row)}>
                  <th scope="row" className={styles.number}>{index + 1}</th>
                  {columns.map((column) => {
                    const error = result?.errors?.[column.key];
                    const errorId = `${id}-${rowKey(row)}-${column.key}`;
                    return (
                      <td key={column.key} className={column.align === "end" ? styles.end : undefined}>
                        {column.render(row, index, {
                          "aria-label": `${index + 1}行目 ${column.header}`,
                          "aria-invalid": error ? true : undefined,
                          "aria-describedby": error ? errorId : undefined,
                        })}
                        {error && <FieldError id={errorId} className={styles.error} text={error} />}
                      </td>
                    );
                  })}
                  {rowResult && (
                    <td>
                      {result && <ToneMark label={result.text} tone={TONES[result.tone]} />}
                    </td>
                  )}
                  <td>
                    <button type="button" aria-label={`${index + 1}行目の行を消す`} onClick={() => onRemoveRow(index)}>
                      行を消す
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
          {totals && (
            <tfoot>
              <tr>
                <th scope="row">合計</th>
                {columns.map((column) => (
                  <td key={column.key} className={column.align === "end" ? styles.end : undefined}>
                    {totals[column.key]}
                  </td>
                ))}
                {rowResult && <td />}
                <td />
              </tr>
            </tfoot>
          )}
        </table>
      </div>
      <div className={styles.footer}>
        <button type="button" aria-disabled={full} aria-describedby={`${id}-limit`} onClick={() => add(1)}>
          行を足す
        </button>
        <span id={`${id}-limit`} role="status" className={styles.limit}>
          {full ? `行は${maxRows}行までです。` : `${rows.length}行（${maxRows}行まで）`}
        </span>
      </div>
    </div>
  );
}
