// PA-16 項目の表示。名前と値の組を罫線で区切る。合計の上は二重の罫線
import type { ReactNode } from "react";
import { EMPTY } from "../format";
import styles from "./FieldList.module.css";

export interface FieldListItem {
  label: string;
  value: ReactNode;
  /** code は番号の書体で左、number は番号の書体で右 */
  kind?: "text" | "code" | "number";
  total?: boolean;
}

export function FieldList({ items }: { items: readonly FieldListItem[] }) {
  return (
    <dl className={styles.list}>
      {items.map((item) => (
        <div
          key={item.label}
          className={styles.pair}
          data-kind={item.kind ?? "text"}
          data-total={item.total || undefined}
        >
          <dt>{item.label}</dt>
          <dd>{item.value === null || item.value === undefined || item.value === "" ? EMPTY : item.value}</dd>
        </div>
      ))}
    </dl>
  );
}
