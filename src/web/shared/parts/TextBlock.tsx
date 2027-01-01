// 読むための文のまとまり（画面の使い方など）。改行は保ち、見出し、対象を選ぶ欄と次の入口、本文の順
import { useId, type ReactNode } from "react";
import { Link } from "react-router";
import styles from "./TextBlock.module.css";

export interface TextBlockProps {
  title: string;
  text: string;
  link?: { to: string; label: string };
  /** 見出しの下に置くもの（対象を選ぶ欄） */
  children?: ReactNode;
}

export function TextBlock({ title, text, link, children }: TextBlockProps) {
  const id = useId();
  return (
    <section className={styles.block} aria-labelledby={id}>
      <h2 id={id} className={styles.title}>
        {title}
      </h2>
      {(children || link) && (
        <div className={styles.tools}>
          {children}
          {link && (
            <Link className={styles.link} to={link.to}>
              {link.label}
            </Link>
          )}
        </div>
      )}
      {/* 長い文はここだけを送る。キーボードでも送れるようにする */}
      <div className={styles.scroll} tabIndex={0} role="group" aria-labelledby={id}>
        <p className={styles.text}>{text}</p>
      </div>
    </section>
  );
}
