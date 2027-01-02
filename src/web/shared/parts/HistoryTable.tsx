// PA-02 のうち、行を選ばない履歴の表（SC-07 の標準単価・SC-08 の同じ組）。全部の行を出し、表の中だけを送る
import type { ReactNode } from "react";
import { EMPTY } from "../format";
import styles from "./HistoryTable.module.css";

export interface HistoryColumn<Row> {
  header: string;
  /** 表の幅の中の割合（%） */
  width: number;
  look?: "code" | "number";
  render: (row: Row) => ReactNode;
}

export interface HistoryTableProps<Row> {
  caption: string;
  columns: readonly HistoryColumn<Row>[];
  rows: readonly Row[];
  rowKey: (row: Row) => string;
}

export function HistoryTable<Row>({ caption, columns, rows, rowKey }: HistoryTableProps<Row>) {
  return (
    <div className={styles.rows} role="group" aria-label={`${caption}の表`} tabIndex={0}>
      <table>
        <caption className="ui-visually-hidden">{caption}</caption>
        <thead>
          <tr>
            {columns.map(({ header, width, look }) => (
              <th
                key={header}
                scope="col"
                style={{ width: `${width}%` }}
                className={look === "number" ? styles.number : undefined}
              >
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={rowKey(row)}>
              {columns.map(({ header, look, render }) => {
                const content = render(row) ?? EMPTY;
                return (
                  <td
                    key={header}
                    className={look && styles[look]}
                    title={typeof content === "string" ? content : undefined}
                  >
                    {content}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
