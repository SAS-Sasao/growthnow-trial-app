// 1 か月の日ごとの表。1〜11 日・12〜22 日・23 日から末日の 3 つに分けて横に並べ、送らずに見せる。
// 日付と曜日の列は部品が持ち、値の列は画面が渡す。月の切り替えは画面が持つ。
// 休みの行は地の色を変えるが、区別は値の列の言葉でも分かるようにする
import type { ReactNode } from "react";
import styles from "./CalendarTable.module.css";

export interface CalendarColumn {
  key: string;
  header: string;
  /** 省くと、残りの幅を使う */
  width?: number;
  /** date は yyyy-mm-dd */
  render: (date: string) => ReactNode;
}

export interface CalendarTableProps {
  /** 表の名前（読み上げに使う） */
  caption: string;
  year: number;
  /** 1〜12 */
  month: number;
  columns: readonly CalendarColumn[];
  isOff?: (date: string) => boolean;
  /** 変えて、まだ保存していない日。行の左の端に印を出す */
  isChanged?: (date: string) => boolean;
}

const WEEKDAYS = ["日", "月", "火", "水", "木", "金", "土"];

/** 曜日の番号（0 が日曜） */
export const dayOfWeek = (date: string): number => new Date(`${date}T00:00:00Z`).getUTCDay();

/** その月の日（yyyy-mm-dd） */
export function datesOfMonth(year: number, month: number): string[] {
  const length = new Date(Date.UTC(year, month, 0)).getUTCDate();
  const two = (n: number) => String(n).padStart(2, "0");
  return Array.from({ length }, (_, i) => `${year}-${two(month)}-${two(i + 1)}`);
}

/** 1 つの列に並べる日の数 */
const DAYS = 11;

function Part({
  dates,
  caption,
  year,
  month,
  columns,
  isOff,
  isChanged,
}: CalendarTableProps & { dates: readonly string[] }) {
  const day = (date: string) => Number(date.slice(8));
  return (
    <table className={styles.table}>
      <caption className="ui-visually-hidden">{`${caption} ${day(dates[0])}〜${day(dates[dates.length - 1])}日`}</caption>
      <colgroup>
        <col style={{ width: 56 }} />
        <col style={{ width: 40 }} />
        {columns.map((column) => (
          <col key={column.key} style={{ width: column.width }} />
        ))}
      </colgroup>
      <thead>
        <tr>
          <th scope="col">日付</th>
          <th scope="col">曜日</th>
          {columns.map((column) => (
            <th key={column.key} scope="col">
              {column.header}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {dates.map((date) => (
          <tr key={date} data-off={isOff?.(date) || undefined} data-changed={isChanged?.(date) || undefined}>
            <th scope="row" className={styles.date}>
              <span className="ui-visually-hidden">{`${year}/`}</span>
              {`${month}/${day(date)}`}
            </th>
            <td>{WEEKDAYS[dayOfWeek(date)]}</td>
            {columns.map((column) => (
              <td key={column.key}>{column.render(date)}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function CalendarTable(props: CalendarTableProps) {
  const dates = datesOfMonth(props.year, props.month);
  const parts = [dates.slice(0, DAYS), dates.slice(DAYS, DAYS * 2), dates.slice(DAYS * 2)];
  return (
    <div className={styles.parts}>
      {parts.map((part) => (
        <Part key={part[0]} {...props} dates={part} />
      ))}
    </div>
  );
}
