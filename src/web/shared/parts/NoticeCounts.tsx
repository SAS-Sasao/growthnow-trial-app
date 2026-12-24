// PA-17 知らせの件数。0 件は出さず、押すと一覧へ進む
import { Link } from "react-router";
import { formatQuantity } from "../format";
import { SYMBOLS } from "../symbols";
import styles from "./NoticeCounts.module.css";

export interface NoticeCount {
  label: string;
  count: number;
  to: string;
  kind?: "情報" | "注意" | "エラー";
}

export function NoticeCounts({ items }: { items: readonly NoticeCount[] }) {
  return (
    <div role="status">
      <ul className={styles.list}>
        {items
          .filter((item) => item.count > 0)
          .map((item) => (
            <li key={item.label} data-kind={item.kind ?? "情報"}>
              <span aria-hidden="true">{SYMBOLS[item.kind ?? "情報"]}</span>
              <Link to={item.to}>
                {item.label} <span className={styles.count}>{formatQuantity(item.count, "件")}</span>
              </Link>
            </li>
          ))}
      </ul>
    </div>
  );
}
