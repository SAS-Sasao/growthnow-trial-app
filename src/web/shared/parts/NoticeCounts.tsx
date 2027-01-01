// PA-17 知らせの件数。0 件は出さず、押すと一覧へ進む
import { Link } from "react-router";
import { formatQuantity } from "../format";
import { SYMBOLS } from "../symbols";
import styles from "./NoticeCounts.module.css";

export interface NoticeCount {
  label: string;
  count: number;
  /** null は行き先がまだ使えない（件数だけを出して押せない） */
  to: string | null;
  kind?: "情報" | "注意" | "エラー";
  /** 画面の文言をそのまま出すとき（件数は文に差し込んである）。省くと「名前 3件」 */
  text?: string;
}

const body = (item: NoticeCount) =>
  item.text ?? (
    <>
      {item.label} <span className={styles.count}>{formatQuantity(item.count, "件")}</span>
    </>
  );

/** title があるときは、見出しを付けて 1 行の区画にする（メニューの知らせ） */
export function NoticeCounts({ items, title }: { items: readonly NoticeCount[]; title?: string }) {
  return (
    <div role="status" className={title ? styles.box : undefined}>
      {title && <strong>{title}</strong>}
      <ul className={styles.list}>
        {items
          .filter((item) => item.count > 0)
          .map((item) => (
            <li key={item.label} data-kind={item.kind ?? "情報"}>
              <span aria-hidden="true">{SYMBOLS[item.kind ?? "情報"]}</span>
              {item.to === null ? <span>{body(item)}</span> : <Link to={item.to}>{body(item)}</Link>}
            </li>
          ))}
      </ul>
    </div>
  );
}
