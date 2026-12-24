// PA-03 検索条件
import { useEffect, useId, useRef, type FormEvent, type ReactNode } from "react";
import { todayJst } from "../format";
import { FieldError } from "./FieldError";
import { isComposing } from "./ime";
import styles from "./SearchPanel.module.css";

export interface DateRange {
  /** yyyy-mm-dd。空は指定なし */
  from: string;
  to: string;
}

export interface DateRangeCondition {
  label: string;
  value: DateRange;
  onChange: (value: DateRange) => void;
  error?: string;
  /** 今日・今週・今月の後に足す速い選び（60 日以内に切れる など） */
  shortcuts?: readonly { label: string; range: (today: string) => DateRange }[];
}

export interface NumberRange {
  /** 半角の数字の文字。空は指定なし */
  from: string;
  to: string;
}

export interface NumberRangeCondition {
  label: string;
  value: NumberRange;
  onChange: (value: NumberRange) => void;
  /** 円・箱 など */
  unit?: string;
  /** 入れ方の例 */
  hint?: string;
  error?: string;
}

export interface SearchPanelProps {
  /** 数の範囲の条件（入金額など） */
  numberRanges?: readonly NumberRangeCondition[];
  onSearch: () => void;
  /** 画面の既定の条件に戻す。渡さなければ「条件を消す」を出さない */
  onClear?: () => void;
  /** 押すと出すものが一覧でないときの言葉（暦を出す）。省くと「探す」 */
  searchLabel?: string;
  dateRanges?: readonly DateRangeCondition[];
  /** 日付の範囲の後に並べる条件の欄 */
  children?: ReactNode;
  searching?: boolean;
  /** 「探す」がその画面の主な操作のとき true。Ctrl+Enter でも探す（操作の帯に主が無い画面で使う） */
  primary?: boolean;
  /** 今日（yyyy-mm-dd）。渡さなければ日本時間の今日 */
  today?: string;
}

const iso = (date: Date) => date.toISOString().slice(0, 10);

export function todayRange(today: string): DateRange {
  return { from: today, to: today };
}

/** 月曜から日曜まで */
export function weekRange(today: string): DateRange {
  const day = new Date(`${today}T00:00:00Z`);
  day.setUTCDate(day.getUTCDate() - ((day.getUTCDay() + 6) % 7));
  const from = iso(day);
  day.setUTCDate(day.getUTCDate() + 6);
  return { from, to: iso(day) };
}

export function monthRange(today: string): DateRange {
  const [year, month] = today.split("-").map(Number);
  return { from: iso(new Date(Date.UTC(year, month - 1, 1))), to: iso(new Date(Date.UTC(year, month, 0))) };
}

// 条件の保持は retained.ts。画面はここからも読める
export { clearRetainedState, useRetainedState } from "./retained";

export function SearchPanel({ onSearch, onClear, dateRanges = [], children, searching = false, primary = false, today, numberRanges = [], searchLabel = "探す" }: SearchPanelProps) {
  const id = useId();
  const base = today ?? todayJst();
  const search = () => {
    if (!searching) onSearch();
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    search();
  };

  // 操作の帯は document で先にキーを受けて既定の動きを止めるので、window で受ければ二重に動かない
  const latest = useRef(search);
  latest.current = search;
  useEffect(() => {
    if (!primary) return;
    const listener = (e: globalThis.KeyboardEvent) => {
      if (e.key !== "Enter" || !e.ctrlKey || e.defaultPrevented || e.isComposing || e.repeat) return;
      if (document.querySelector("dialog[open]")) return;
      e.preventDefault();
      latest.current();
    };
    window.addEventListener("keydown", listener);
    return () => window.removeEventListener("keydown", listener);
  }, [primary]);

  return (
    <form
      className={styles.panel}
      role="search"
      aria-label="検索条件"
      noValidate
      onSubmit={submit}
      onKeyDown={(event) => {
        if (event.key === "Enter" && isComposing(event)) event.preventDefault();
      }}
    >
      <div className={styles.conditions}>
        {dateRanges.map((range, index) => {
          const hintId = `${id}-${index}-hint`;
          const errorId = `${id}-${index}-error`;
          const described = range.error ? `${hintId} ${errorId}` : hintId;
          return (
            <fieldset key={range.label} className={styles.range}>
              <legend>{range.label}</legend>
              <div className={styles.dates}>
                {(["from", "to"] as const).map((end) => (
                  <label key={end} className={styles.date}>
                    <span>{end === "from" ? "から" : "まで"}</span>
                    <input
                      type="date"
                      aria-label={`${range.label} ${end === "from" ? "から" : "まで"}`}
                      aria-invalid={range.error ? true : undefined}
                      aria-describedby={described}
                      value={range.value[end]}
                      onChange={(e) => range.onChange({ ...range.value, [end]: e.target.value })}
                    />
                  </label>
                ))}
              </div>
              <div className={styles.shortcuts}>
                <button type="button" onClick={() => range.onChange(todayRange(base))}>今日</button>
                <button type="button" onClick={() => range.onChange(weekRange(base))}>今週</button>
                <button type="button" onClick={() => range.onChange(monthRange(base))}>今月</button>
                {range.shortcuts?.map((shortcut) => (
                  <button key={shortcut.label} type="button" onClick={() => range.onChange(shortcut.range(base))}>
                    {shortcut.label}
                  </button>
                ))}
              </div>
              <span id={hintId} className={styles.hint}>例: 2026/1/5</span>
              {range.error && <FieldError id={errorId} className={styles.error} text={range.error} />}
            </fieldset>
          );
        })}
        {numberRanges.map((range, index) => {
          const errorId = `${id}-number-${index}-error`;
          const hintId = `${id}-number-${index}-hint`;
          const described = [range.hint && hintId, range.error && errorId].filter(Boolean).join(" ") || undefined;
          return (
            <fieldset key={range.label} className={styles.range}>
              <legend>{range.unit ? `${range.label}（${range.unit}）` : range.label}</legend>
              <div className={styles.dates}>
                {(["from", "to"] as const).map((end) => (
                  <label key={end} className={styles.date}>
                    <span>{end === "from" ? "から" : "まで"}</span>
                    <input
                      type="text"
                      inputMode="numeric"
                      size={12}
                      className={styles.number}
                      aria-label={`${range.label} ${end === "from" ? "から" : "まで"}`}
                      aria-invalid={range.error ? true : undefined}
                      aria-describedby={described}
                      value={range.value[end]}
                      onChange={(e) => range.onChange({ ...range.value, [end]: e.target.value })}
                    />
                  </label>
                ))}
              </div>
              {range.hint && <span id={hintId} className={styles.hint}>{range.hint}</span>}
              {range.error && <FieldError id={errorId} className={styles.error} text={range.error} />}
            </fieldset>
          );
        })}
        {children}
      </div>
      <div className={styles.actions}>
        <button
          type="submit"
          data-variant={primary ? "primary" : undefined}
          aria-keyshortcuts={primary ? "Control+Enter" : undefined}
          aria-disabled={searching}
        >
          {searchLabel}
        </button>
        {onClear && <button type="button" onClick={onClear}>条件を消す</button>}
      </div>
    </form>
  );
}
