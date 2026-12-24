// 1 か月の日ごとの表。日付と曜日の列は部品が持ち、値の列は画面が渡す。月の切り替えは TargetTabs と組で使う。
// 休みの行は地の色を変えるが、区別は値の列の言葉でも分かるようにする
import type { ReactNode } from "react";
import { formatDate } from "../format";
import styles from "./CalendarTable.module.css";

export interface CalendarColumn {
  key: string;
  header: string;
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

export function CalendarTable({ caption, year, month, columns, isOff }: CalendarTableProps) {
  return (
    <div className={styles.frame}>
      <table className={styles.table}>
        <caption className="ui-visually-hidden">{caption}</caption>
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
          {datesOfMonth(year, month).map((date) => (
            <tr key={date} data-off={isOff?.(date) || undefined}>
              <th scope="row" className={styles.date}>
                {formatDate(date)}
              </th>
              <td>{WEEKDAYS[dayOfWeek(date)]}</td>
              {columns.map((column) => (
                <td key={column.key}>{column.render(date)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
