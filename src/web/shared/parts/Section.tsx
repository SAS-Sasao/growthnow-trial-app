// 選んだ 1 件の中の区切り（利用者・社員・役割 など）。見出しと罫線で分ける
import { useId, type ReactNode } from "react";
import styles from "./Section.module.css";

export function Section({ title, children }: { title: string; children: ReactNode }) {
  const id = useId();
  return (
    <section className={styles.section} aria-labelledby={id}>
      <h3 id={id} className={styles.title}>
        {title}
      </h3>
      {children}
    </section>
  );
}
