// PA-03 検索条件
import { useEffect, useId, useRef, useState, type FormEvent, type ReactNode } from "react";
import { todayJst } from "../format";
import { HALF_TEXT, incomplete } from "../screen/DateEntry";
import { hidden_count } from "../screen/SearchConditions";
import { DateInput } from "./DateInput";
import { FieldError } from "./FieldError";
import { isComposing } from "./ime";
import styles from "./SearchPanel.module.css";
import { useWorking } from "./working";

export interface DateRange {
  /** yyyy-mm-dd（日時の条件は yyyy-mm-ddThh:mm）。空は指定なし */
  from: string;
  to: string;
}

export interface DateRangeCondition {
  label: string;
  /** 日付と時刻で入れる（分まで）。今日・今週・今月は、始まりの日の 0:00 から終わりの日の 23:59 まで */
  time?: boolean;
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

/** 「ほかの条件」を押すと開く条件 */
export interface MoreConditions {
  /** 入れている値と、はじめの値。閉じているときに、入っている数を出す */
  values: Readonly<Record<string, unknown>>;
  defaults: Readonly<Record<string, unknown>>;
  dateRanges?: readonly DateRangeCondition[];
  numberRanges?: readonly NumberRangeCondition[];
  children?: ReactNode;
  /** この中の条件で探した状態で画面を開くとき true。はじめから開いておく */
  startOpen?: boolean;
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
  /** はじめに出す条件に入らない条件 */
  more?: MoreConditions;
  searching?: boolean;
  /** 「探す」がその画面の主な操作のとき true。Ctrl+Enter でも探す（操作の帯に主が無い画面で使う）。色は付けない（塗るのは帯の F9 だけ） */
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

/** 日付の範囲を、始まりの日の最初の分から終わりの日の最後の分までにする */
export function wholeDays({ from, to }: DateRange): DateRange {
  return { from: `${from}T00:00`, to: `${to}T23:59` };
}

// 条件の保持は retained.ts。画面はここからも読める
export { clearRetainedState, useRetainedState } from "./retained";

export function SearchPanel({
  onSearch,
  onClear,
  dateRanges = [],
  children,
  searching = false,
  primary = false,
  today,
  numberRanges = [],
  more,
  searchLabel = "探す",
}: SearchPanelProps) {
  const id = useId();
  const { working, typed } = useWorking();
  const base = today ?? todayJst();
  const [opened, setOpened] = useState(more?.startOpen === true);
  /** 一度離れた日付の条件。打っている途中では、途中までの誤りを出さない */
  const [left, setLeft] = useState<readonly string[]>([]);
  // 閉じている所の誤りは見えないので、誤りと途中までの日付がある間は開いておく
  const wrong = [...(more?.dateRanges ?? []), ...(more?.numberRanges ?? [])].some(
    (range) => range.error || incomplete(range.value),
  );
  const open = opened || wrong;
  const count = more && !open ? hidden_count(more.values, more.defaults) : 0;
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

  // 範囲の条件。はじめに出す所と「ほかの条件」の中で同じ形にする
  const ranges = (part: string, dates: readonly DateRangeCondition[], numbers: readonly NumberRangeCondition[]) => (
    <>
      {dates.map((range, index) => {
        const hintId = `${id}-${part}date-${index}-hint`;
        const errorId = `${id}-${part}date-${index}-error`;
        const error = range.error ?? (left.includes(range.label) && incomplete(range.value) ? HALF_TEXT : undefined);
        const described = error ? `${hintId} ${errorId}` : hintId;
        const pick = (days: DateRange) => !working && range.onChange(range.time ? wholeDays(days) : days);
        return (
          <fieldset key={range.label} className={styles.range}>
            <legend>{range.label}</legend>
            <div className={styles.controls}>
              <div className={styles.dates}>
                {(["from", "to"] as const).map((end) => (
                  <label key={end} className={styles.date}>
                    <DateInput
                      {...typed}
                      type={range.time ? "datetime-local" : "date"}
                      aria-label={`${range.label} ${end === "from" ? "から" : "まで"}`}
                      aria-invalid={(range.error ?? (error && incomplete(range.value[end]))) ? true : undefined}
                      aria-describedby={described}
                      value={range.value[end]}
                      onChange={(value) => range.onChange({ ...range.value, [end]: value })}
                      onBlur={() => setLeft((now) => (now.includes(range.label) ? now : [...now, range.label]))}
                    />
                    <span>{end === "from" ? "から" : "まで"}</span>
                  </label>
                ))}
              </div>
              <div className={styles.shortcuts}>
                <button type="button" onClick={() => pick(todayRange(base))}>
                  今日
                </button>
                <button type="button" onClick={() => pick(weekRange(base))}>
                  今週
                </button>
                <button type="button" onClick={() => pick(monthRange(base))}>
                  今月
                </button>
                {range.shortcuts?.map((shortcut) => (
                  <button key={shortcut.label} type="button" onClick={() => pick(shortcut.range(base))}>
                    {shortcut.label}
                  </button>
                ))}
              </div>
            </div>
            <span id={hintId} className={styles.hint}>
              {range.time ? "例: 2026/1/5 9:00" : "例: 2026/1/5"}
            </span>
            {error && <FieldError id={errorId} className={styles.error} text={error} />}
          </fieldset>
        );
      })}
      {numbers.map((range, index) => {
        const errorId = `${id}-${part}number-${index}-error`;
        const hintId = `${id}-${part}number-${index}-hint`;
        const described = [range.hint && hintId, range.error && errorId].filter(Boolean).join(" ") || undefined;
        return (
          <fieldset key={range.label} className={styles.range}>
            <legend>{range.unit ? `${range.label}（${range.unit}）` : range.label}</legend>
            <div className={styles.dates}>
              {(["from", "to"] as const).map((end) => (
                <label key={end} className={styles.date}>
                  <input
                    {...typed}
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
                  <span>{end === "from" ? "から" : "まで"}</span>
                </label>
              ))}
            </div>
            {range.hint && (
              <span id={hintId} className={styles.hint}>
                {range.hint}
              </span>
            )}
            {range.error && <FieldError id={errorId} className={styles.error} text={range.error} />}
          </fieldset>
        );
      })}
    </>
  );

  return (
    <form
      className={styles.panel}
      role="search"
      aria-label="検索条件"
      data-names="top"
      noValidate
      onSubmit={submit}
      onKeyDown={(event) => {
        if (event.key === "Enter" && isComposing(event)) event.preventDefault();
      }}
    >
      <div className={more ? `${styles.conditions} ${styles.oneLine}` : styles.conditions}>
        {ranges("", dateRanges, numberRanges)}
        {children}
        {more && (
          <button
            type="button"
            className={styles.more}
            aria-expanded={open}
            aria-controls={`${id}-more`}
            onClick={() => setOpened(!open)}
          >
            {count > 0 ? `ほかの条件 ${count}` : "ほかの条件"}
          </button>
        )}
      </div>
      <div className={styles.actions}>
        <button type="submit" aria-keyshortcuts={primary ? "Control+Enter" : undefined} aria-disabled={searching}>
          {searchLabel}
        </button>
        {onClear && (
          <button type="button" onClick={onClear}>
            条件を消す
          </button>
        )}
      </div>
      {more && (
        <div id={`${id}-more`} className={styles.moreConditions} hidden={!open}>
          {open && (
            <>
              {ranges("more-", more.dateRanges ?? [], more.numberRanges ?? [])}
              {more.children}
            </>
          )}
        </div>
      )}
    </form>
  );
}
