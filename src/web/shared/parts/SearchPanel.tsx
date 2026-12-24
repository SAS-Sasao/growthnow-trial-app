// PA-03 検索条件
import { useCallback, useEffect, useId, useRef, useState, type FormEvent, type ReactNode } from "react";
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
  error?: string;
}

export interface SearchPanelProps {
  /** 数の範囲の条件（入金額など） */
  numberRanges?: readonly NumberRangeCondition[];
  onSearch: () => void;
  /** 画面の既定の条件に戻す */
  onClear: () => void;
  dateRanges?: readonly DateRangeCondition[];
  /** 日付の範囲の後に並べる条件の欄 */
  children?: ReactNode;
  searching?: boolean;
  /** 「探す」がその画面の主な操作のとき true。Ctrl+Enter でも探す（操作の帯に主が無い画面で使う） */
  primary?: boolean;
  /** 今日（yyyy-mm-dd）。渡さなければ日本時間の今日 */
  today?: string;
}

function japanToday(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Tokyo", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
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

// 残す条件はこのモジュールの中（メモリ）だけに持つ。読み込み直すと消え、ブラウザの保存場所には書かない
const retained = new Map<string, unknown>();

/**
 * 残した条件をすべて捨てる。ログアウト・ログインの期限切れ・利用者の交代のときに必ず呼ぶ
 * （共有の端末で、前の人の条件が次の人に出ないようにする）
 */
export function clearRetainedState(): void {
  retained.clear();
}

/** 画面を戻ったときも条件を残す（画面の中の移動の間）。key は画面ごとに変える */
export function useRetainedState<T>(key: string, defaults: T): [T, (value: T) => void, () => void] {
  const [value, setValue] = useState<T>(() => (retained.has(key) ? (retained.get(key) as T) : defaults));
  const set = useCallback(
    (next: T) => {
      retained.set(key, next);
      setValue(next);
    },
    [key],
  );
  const reset = () => {
    retained.delete(key);
    setValue(defaults);
  };
  return [value, set, reset];
}

export function SearchPanel({ onSearch, onClear, dateRanges = [], children, searching = false, primary = false, today, numberRanges = [] }: SearchPanelProps) {
  const id = useId();
  const base = today ?? japanToday();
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
              </div>
              <span id={hintId} className={styles.hint}>例: 2026/1/5</span>
              {range.error && <FieldError id={errorId} className={styles.error} text={range.error} />}
            </fieldset>
          );
        })}
        {numberRanges.map((range, index) => {
          const errorId = `${id}-number-${index}-error`;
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
                      aria-describedby={range.error ? errorId : undefined}
                      value={range.value[end]}
                      onChange={(e) => range.onChange({ ...range.value, [end]: e.target.value })}
                    />
                  </label>
                ))}
              </div>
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
          探す
        </button>
        <button type="button" onClick={onClear}>条件を消す</button>
      </div>
    </form>
  );
}
