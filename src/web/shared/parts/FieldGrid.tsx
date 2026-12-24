// 伝票の見出しや区画の欄の並び。広いときは入るだけ横に、狭いときは 1 列
import type { ReactNode } from "react";
import styles from "./FieldGrid.module.css";

export function FieldGrid({ children }: { children: ReactNode }) {
  return <div className={styles.grid}>{children}</div>;
}
