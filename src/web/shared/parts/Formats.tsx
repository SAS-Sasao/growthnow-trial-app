// PA-09 書式。右寄せは置く側（表の列・項目の表示）が決める
import {
  formatCode,
  formatDate,
  formatDateTime,
  formatFlag,
  formatMoney,
  formatQuantity,
  type FormatValue,
} from "../format";
import styles from "./Formats.module.css";

export function Money({ value, decimals }: { value: FormatValue; decimals?: 0 | 2 }) {
  return <span className={styles.figure}>{formatMoney(value, { decimals })}</span>;
}

export function Quantity({ value, unit = "" }: { value: FormatValue; unit?: string }) {
  return <span className={styles.figure}>{formatQuantity(value, unit)}</span>;
}

export function DateText({ value }: { value: FormatValue }) {
  return <span className={styles.date}>{formatDate(value)}</span>;
}

export function DateTimeText({ value }: { value: FormatValue }) {
  return <span className={styles.date}>{formatDateTime(value)}</span>;
}

export function Code({ value }: { value: FormatValue }) {
  return <span className={styles.figure}>{formatCode(value)}</span>;
}

export function Flag({ value, word }: { value: boolean | null | undefined; word: string }) {
  return <span>{formatFlag(value, word)}</span>;
}
