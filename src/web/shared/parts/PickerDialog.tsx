// PA-06 探して選ぶ小窓
// 外側が form や表のことがあるので、中に form を置かず、キーの操作は外へ伝えない
import { useEffect, useId, useRef, useState, type RefObject } from "react";
import { EMPTY, formatMoney } from "../format";
import { messageFromError, type CommonMessage } from "../messages";
import { DataTable, LIST_LIMIT, type Column } from "./DataTable";
import { isComposing } from "./ime";
import { Message } from "./Message";
import styles from "./PickerDialog.module.css";
import type { PickerDefinition, PickerRow } from "./pickers";
import { statusTone } from "../statuses";
import { ToneMark } from "./StatusMark";

/** 小窓の 1 ページの件数。search は、この件数で区切ったページを返す */
const PAGE_SIZE = 50;

export interface PickerSearchResult<R extends string> {
  /** 今のページの行（1 ページ 50 件） */
  rows: readonly PickerRow<R>[];
  /** 条件に合う全部の件数 */
  total: number;
  overLimit?: boolean;
}

export type PickerOptions<C extends string> = Partial<Record<C, readonly { value: string; label: string }[]>>;

export interface PickerDialogProps<C extends string, R extends string> {
  open: boolean;
  definition: PickerDefinition<C, R>;
  /** page は 1 始まり */
  search: (conditions: Partial<Record<C, string>>, page: number) => Promise<PickerSearchResult<R>>;
  onSelect: (row: PickerRow<R>) => void;
  onClose: () => void;
  /** select の条件の選択肢 */
  options?: PickerOptions<C>;
  /** 閉じたときに焦点を戻す欄 */
  returnFocusRef?: RefObject<HTMLElement | null>;
}

export function PickerDialog<C extends string, R extends string>(props: PickerDialogProps<C, R>) {
  return props.open ? <OpenPicker {...props} /> : null;
}

function OpenPicker<C extends string, R extends string>({
  definition,
  search,
  onSelect,
  onClose,
  options,
  returnFocusRef,
}: PickerDialogProps<C, R>) {
  const id = useId();
  const dialog = useRef<HTMLDialogElement>(null);
  const sequence = useRef(0);
  const [conditions, setConditions] = useState<Partial<Record<C, string>>>({});
  // 出ている結果と、その結果を引いた条件とページ（ページ送りは、打ちかけの条件でなくこの条件で引く）
  const [found, setFound] = useState<{
    result: PickerSearchResult<R>;
    query: Partial<Record<C, string>>;
    page: number;
  } | null>(null);
  const [loading, setLoading] = useState<"search" | "page" | null>(null);
  const [failed, setFailed] = useState<CommonMessage | null>(null);

  // 先に窓を閉じてから（modal の外は焦点を受けない）、呼び出し側へ知らせて欄へ戻る
  const close = (picked?: PickerRow<R>) => {
    dialog.current?.close();
    if (picked) onSelect(picked);
    onClose();
    returnFocusRef?.current?.focus();
  };

  // 探すと 1 ページ目。ページ送りの間は、今の行を出したままにする（押したボタンが消えないように）
  const run = async (query: Partial<Record<C, string>> = conditions, page = 1, kind: "search" | "page" = "search") => {
    const turn = ++sequence.current;
    setLoading(kind);
    setFailed(null);
    try {
      const result = await search(query, page);
      if (turn === sequence.current) setFound({ result, query, page });
    } catch (failure) {
      if (turn === sequence.current) {
        setFound(null);
        setFailed(messageFromError(failure, { 対象: definition.subject, 上限: LIST_LIMIT }));
      }
    } finally {
      if (turn === sequence.current) setLoading(null);
    }
  };

  // 開いたら条件の欄へ移り、条件なしの一覧を出す
  useEffect(() => {
    const element = dialog.current;
    if (element && !element.open) {
      element.showModal();
      element.querySelector<HTMLElement>("input, select")?.focus();
    }
    void run({});
    // 開いたときの 1 回だけ
  }, []);

  const columns: (Column<PickerRow<R>> & { sortable?: false })[] = definition.columns.map((column) => ({
    key: column.key,
    header: column.label,
    align: column.align,
    mono: column.mono,
    render: (row) => {
      const value = row[column.key];
      if (column.format === "money") return formatMoney(value);
      if (value === null || value === "") return EMPTY;
      if (column.statusKind) {
        return <ToneMark label={String(value)} tone={statusTone(column.statusKind, String(value))} />;
      }
      // 条件に選択肢がある列は、値（コード）でなく選択肢の名前で出す
      const choices = options?.[column.key as string as C];
      return choices?.find((choice) => choice.value === value)?.label ?? value;
    },
  }));

  return (
    <dialog
      ref={dialog}
      className={styles.dialog}
      aria-labelledby={`${id}-title`}
      onCancel={(event) => {
        event.preventDefault();
        close();
      }}
      onKeyDown={(event) => event.stopPropagation()}
      onClick={(event) => event.stopPropagation()}
    >
      <div className={styles.head}>
        <h2 id={`${id}-title`}>{definition.title}</h2>
        <button type="button" onClick={() => close()}>
          閉じる
        </button>
      </div>
      <div
        className={styles.conditions}
        role="search"
        onKeyDown={(event) => {
          if (event.key !== "Enter" || !(event.target instanceof HTMLInputElement)) return;
          event.preventDefault();
          if (!isComposing(event)) void run();
        }}
      >
        {definition.conditions.map((condition) => {
          const fieldId = `${id}-${condition.key}`;
          const value = conditions[condition.key] ?? "";
          const change = (next: string) => setConditions((c) => ({ ...c, [condition.key]: next }));
          return (
            <div key={condition.key} className={styles.field}>
              <label htmlFor={fieldId}>{condition.label}</label>
              {condition.kind === "select" ? (
                <select id={fieldId} value={value} onChange={(e) => change(e.target.value)}>
                  <option value="">指定なし</option>
                  {options?.[condition.key]?.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  id={fieldId}
                  type="text"
                  value={value}
                  aria-describedby={condition.hint ? `${fieldId}-hint` : undefined}
                  onChange={(e) => change(e.target.value)}
                />
              )}
              {condition.hint && (
                <span id={`${fieldId}-hint`} className={styles.hint}>
                  {condition.hint}
                </span>
              )}
            </div>
          );
        })}
        <div className={styles.actions}>
          <button type="button" aria-disabled={loading !== null} onClick={() => void run()}>
            探す
          </button>
          <button
            type="button"
            onClick={() => {
              setConditions({});
              void run({});
            }}
          >
            条件を消す
          </button>
        </div>
      </div>
      {failed && <Message kind={failed.kind} text={failed.text} />}
      {!failed && (
        <DataTable
          caption={`${definition.subject}の一覧`}
          subject={definition.subject}
          columns={columns}
          rows={found?.result.rows ?? []}
          total={found?.result.total ?? 0}
          page={found?.page ?? 1}
          unread={false}
          pageSize={PAGE_SIZE}
          onPageChange={(next) => {
            if (found) void run(found.query, next, "page");
          }}
          overLimit={found?.result.overLimit}
          loading={loading === "search" || !found}
          rowKey={(row) => row.id}
          onActivate={(row) => close(row)}
        />
      )}
    </dialog>
  );
}
