// PA-22 選んだ 1 件の区画。一覧の下か右に置く（置き場所は型の枠が決める）
import { useEffect, useId, useRef, type ReactNode } from "react";
import styles from "./DetailPane.module.css";

export interface DetailPaneProps {
  /** 選んだ行の番号。null なら区画を出さない */
  selectedNo: string | null;
  /** 区画の名前（受注の中身 など）。番号と並べて見出しにする */
  title: string;
  onClose: () => void;
  /** 画面を開いたときから出している空の区画。焦点を移さない */
  keepFocus?: boolean;
  children: ReactNode;
}

export function DetailPane({ selectedNo, title, onClose, keepFocus = false, children }: DetailPaneProps) {
  const id = useId();
  const pane = useRef<HTMLElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const origin = useRef<HTMLElement | null>(null);

  // 行を選んだら、その行を覚えて区画の見出しへ移る
  useEffect(() => {
    if (selectedNo === null || keepFocus) return;
    const active = document.activeElement;
    if (active instanceof HTMLElement && active !== document.body && !pane.current?.contains(active)) {
      origin.current = active;
    }
    heading.current?.focus();
  }, [selectedNo, keepFocus]);

  if (selectedNo === null) return null;

  const close = () => {
    const back = origin.current;
    onClose();
    if (back?.isConnected) back.focus();
  };

  return (
    <section ref={pane} className={styles.pane} aria-labelledby={`${id}-title`}>
      <div className={styles.head}>
        <h2 ref={heading} id={`${id}-title`} tabIndex={-1}>
          <span className={styles.number}>{selectedNo}</span>
          {title}
        </h2>
        <button type="button" onClick={close}>閉じる</button>
      </div>
      <div className={styles.body}>{children}</div>
    </section>
  );
}
