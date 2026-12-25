// 読むための文のまとまり（画面の使い方など）。改行は保ち、見出しと本文と次の入口の順
import { useId, type ReactNode } from "react";
import { Link } from "react-router";
import styles from "./TextBlock.module.css";

export interface TextBlockProps {
  title: string;
  text: string;
  link?: { to: string; label: string };
  /** 見出しの上に置くもの（対象を選ぶ欄） */
  children?: ReactNode;
}

export function TextBlock({ title, text, link, children }: TextBlockProps) {
  const id = useId();
  return (
    <section className={styles.block} aria-labelledby={id}>
      {children}
      <h2 id={id} className={styles.title}>
        {title}
      </h2>
      <p className={styles.text}>{text}</p>
      {link && (
        <p>
          <Link className={styles.link} to={link.to}>
            {link.label}
          </Link>
        </p>
      )}
    </section>
  );
}
