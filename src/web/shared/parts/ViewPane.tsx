// PA-22 見るだけの欄。登録の無い一覧の画面で、選んだ 1 件の全部の項目を、条件と一覧の右に重ねて出す（置き場所は一覧の型の枠が決める）
import { useEffect, useId, useLayoutEffect, useRef, type ReactNode } from "react";
import { EMPTY } from "../format";
import { DetailPane } from "./DetailPane";
import styles from "./ViewPane.module.css";

export interface ViewPaneProps {
  /** 選んだ行の番号。一覧の行の key と同じ値 */
  rowKey: string;
  /** 欄の名前（操作記録 など） */
  title: string;
  onClose: () => void;
  /** 560px にする。省くと登録の欄と同じ 424px */
  wide?: boolean;
  children: ReactNode;
}

const CONTROLS = "button, a[href], input, select, textarea";

/** 欄の下に隠れた物を、見えないまま選べないようにする。戻すときに呼ぶ関数を返す */
function hideUnder(pane: HTMLElement): () => void {
  const over = pane.getBoundingClientRect();
  const hidden = [...(pane.parentElement?.querySelectorAll<HTMLElement>(CONTROLS) ?? [])].filter((control) => {
    if (pane.contains(control) || control.closest("table")) return false;
    const r = control.getBoundingClientRect();
    return r.right > over.left && r.left < over.right && r.bottom > over.top && r.top < over.bottom;
  });
  for (const control of hidden) control.style.visibility = "hidden";
  return () => {
    for (const control of hidden) control.style.visibility = "";
  };
}

export function ViewPane({ rowKey, title, onClose, wide, children }: ViewPaneProps) {
  const pane = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    const self = pane.current;
    if (!self?.parentElement) return;
    let restore = hideUnder(self);
    const observer = new ResizeObserver(() => {
      restore();
      restore = hideUnder(self);
    });
    observer.observe(self.parentElement);
    return () => {
      observer.disconnect();
      restore();
    };
  }, []);

  // 閉じた後は、開いていた行へ戻る。ほかの所へ移っているときは動かさない
  const latest = useRef(rowKey);
  latest.current = rowKey;
  useEffect(
    () => () => {
      if (document.activeElement !== document.body) return;
      document.querySelector<HTMLElement>(`[data-row-key="${CSS.escape(latest.current)}"]`)?.focus();
    },
    [],
  );

  return (
    <div ref={pane} className={wide ? `${styles.view} ${styles.wide}` : styles.view}>
      <DetailPane selectedNo={rowKey} title={title} onClose={onClose}>
        {children}
      </DetailPane>
    </div>
  );
}

export interface ViewFact {
  label: string;
  value: ReactNode;
  /** 番号の書体にする */
  code?: boolean;
}

/** 見るだけの項目。1 列に並べ、長い値は折り返して全部を見せる */
export function ViewFacts({ items }: { items: readonly ViewFact[] }) {
  return (
    <dl className={styles.facts}>
      {items.map((item) => (
        <div key={item.label} className={styles.fact}>
          <dt>{item.label}</dt>
          <dd className={item.code ? styles.code : undefined}>{item.value || EMPTY}</dd>
        </div>
      ))}
    </dl>
  );
}

/** 長い文の箱。欄の残りの高さを使い、箱の中だけを送る。Tab で入り、上下の矢印のキーで送れる */
export function ViewText({ label, text }: { label: string; text?: string | null }) {
  const id = useId();
  return (
    <div className={styles.long}>
      <h3 id={id}>{label}</h3>
      <div className={styles.text} role="group" aria-labelledby={id} tabIndex={0}>
        {text || EMPTY}
      </div>
    </div>
  );
}
