// SC-35 の対象の年の行。年と物流センターを選んで暦を出し、前と次の月へ移る。誤りは行の下に 1 行で並べる
import { useId } from "react";
import { FieldError, SelectField, TextField, type FieldOption } from "../../../../shared";
import styles from "./CalendarTarget.module.css";

export interface CalendarTargetProps {
  year: string;
  center: string;
  centers: readonly FieldOption[];
  errors: { year?: string; center?: string };
  /** 出している年。まだ出していなければ、月の切り替えを置かない */
  shownYear?: number;
  month: number;
  onYear: (year: string) => void;
  onCenter: (center: string) => void;
  onLeave: () => void;
  onShow: () => void;
  onMonth: (month: number) => void;
  /** ほかの人が先に更新したときに渡す */
  onReload?: () => void;
}

export function CalendarTarget(props: CalendarTargetProps) {
  const { year, center, centers, errors, shownYear, month, onYear, onCenter, onLeave, onShow, onMonth, onReload } =
    props;
  const id = useId();
  const wrong = [errors.year, errors.center].filter((text) => text !== undefined);
  return (
    <form
      className={styles.target}
      role="search"
      aria-label="出す暦の条件"
      data-names="top"
      noValidate
      onBlur={onLeave}
      onSubmit={(e) => {
        e.preventDefault();
        onShow();
      }}
    >
      <div className={styles.year}>
        <TextField
          label="年"
          required
          code
          maxLength={4}
          inputMode="numeric"
          error={errors.year}
          value={year}
          onChange={onYear}
        />
      </div>
      <div className={styles.center}>
        <SelectField
          label="物流センター"
          required
          placeholder="選んでください"
          options={centers}
          error={errors.center}
          value={center}
          onChange={onCenter}
        />
      </div>
      <button type="submit">暦を出す</button>
      {shownYear !== undefined && (
        <div className={styles.month} role="group" aria-label="出している月">
          <button
            type="button"
            aria-disabled={month === 1 || undefined}
            onClick={() => month > 1 && onMonth(month - 1)}
          >
            前の月
          </button>
          <strong aria-live="polite">{`${shownYear} 年 ${month} 月`}</strong>
          <button
            type="button"
            aria-disabled={month === 12 || undefined}
            onClick={() => month < 12 && onMonth(month + 1)}
          >
            次の月
          </button>
        </div>
      )}
      {onReload && (
        <div className={styles.reload}>
          <span id={`${id}-reload`}>読み直すと、入れた値は消えます</span>
          <button type="button" aria-describedby={`${id}-reload`} onClick={onReload}>
            読み直す
          </button>
        </div>
      )}
      {wrong.length > 0 && (
        // 読み上げは欄ごとの誤りが持つ
        <div className={styles.errors} aria-hidden="true">
          {wrong.map((text) => (
            <FieldError key={text} text={text} />
          ))}
        </div>
      )}
    </form>
  );
}
