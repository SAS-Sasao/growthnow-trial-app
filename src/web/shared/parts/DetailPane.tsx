// PA-22 登録の欄。一覧の右に置き、選んだ 1 件の中身の表示・変更と、新しく入れるときの入力に使う（置き場所は型の枠が決める）。
// 中は PaneGroup で区切り、横に並べる 2 つの欄は PanePair、見るだけの項目は PaneFacts で組む
import { useEffect, useId, useRef, type ReactNode } from "react";
import styles from "./DetailPane.module.css";

export interface DetailPaneProps {
  /** 選んだ 1 件の番号か「新規」。null なら区画を出さない */
  selectedNo: string | null;
  /** 区画の名前（受注の中身 など）か、選んだ 1 件の名前。番号と並べて見出しにする */
  title: string;
  /** title が 1 件の名前のときの、区画の名前。読み上げの名前の終わりに足す */
  kind?: string;
  /** 渡すと「閉じる」を出す。いつも出しておく登録の欄では渡さない */
  onClose?: () => void;
  /** 画面を開いたときから出している空の区画。焦点を移さない */
  keepFocus?: boolean;
  /** 新しく入れる操作をした回数。増えるたびに最初の欄へ移る */
  newCount?: number;
  /** ほかの人が先に更新したときに渡す。見出しの右に「読み直す」を出す */
  onReload?: () => void;
  children: ReactNode;
}

const FIELDS = "input:not([type=hidden], :disabled), select:not(:disabled), textarea:not(:disabled)";

export function DetailPane({
  selectedNo,
  title,
  kind,
  onClose,
  keepFocus = false,
  newCount = 0,
  onReload,
  children,
}: DetailPaneProps) {
  const id = useId();
  const pane = useRef<HTMLElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const body = useRef<HTMLDivElement>(null);
  const origin = useRef<HTMLElement | null>(null);

  // 行を選んだら、その行を覚えて区画の見出しへ移る
  useEffect(() => {
    if (selectedNo === null || keepFocus) return;
    const active = document.activeElement;
    if (active instanceof HTMLElement && active !== document.body && !pane.current?.contains(active)) {
      origin.current = active;
    }
    body.current?.scrollTo(0, 0);
    heading.current?.focus();
  }, [selectedNo, keepFocus]);

  // 新しく入れるときは、見出しでなく最初の欄へ移る（上の効果の後に動く）
  useEffect(() => {
    if (newCount > 0) body.current?.querySelector<HTMLElement>(FIELDS)?.focus();
  }, [newCount]);

  if (selectedNo === null) return null;

  const close = () => {
    const back = origin.current;
    onClose?.();
    if (back?.isConnected) back.focus();
  };

  return (
    <section
      ref={pane}
      className={styles.pane}
      aria-label={kind && `${selectedNo} ${title} ${kind}`}
      aria-labelledby={kind ? undefined : `${id}-title`}
      data-entry=""
    >
      <div className={styles.head}>
        <h2 ref={heading} id={`${id}-title`} tabIndex={-1}>
          <span className={styles.number} title={selectedNo}>
            {selectedNo}
          </span>
          <span className={styles.title} title={title}>
            {title}
          </span>
        </h2>
        {onReload && (
          <button
            type="button"
            aria-describedby={`${id}-reload`}
            onClick={() => {
              // 押すとボタンは消えるので、先に見出しへ移る
              heading.current?.focus();
              onReload();
            }}
          >
            読み直す
          </button>
        )}
        {onClose && (
          <button type="button" onClick={close}>
            閉じる
          </button>
        )}
      </div>
      {onReload && (
        <p id={`${id}-reload`} className={styles.note}>
          読み直すと、入れた値は消えます
        </p>
      )}
      <div ref={body} className={styles.body}>
        {children}
      </div>
    </section>
  );
}

/** 登録の欄の中のまとまり。2 つ目からは上に細い罫線を引く。action は右上に置く操作 */
export function PaneGroup({ label, action, children }: { label: string; action?: ReactNode; children: ReactNode }) {
  return (
    <div role="group" aria-label={label} className={styles.group}>
      {children}
      {action && <div className={styles.groupAction}>{action}</div>}
    </div>
  );
}

/** 1 行に並べる 2 つの欄。狭い幅では縦に並べる */
export function PanePair({ children }: { children: ReactNode }) {
  return (
    <div className={styles.pair} data-pair="">
      {children}
    </div>
  );
}

/** 操作と、それに使う欄の並び */
export function PaneOperations({ children }: { children: ReactNode }) {
  return <div className={styles.operations}>{children}</div>;
}

export interface PaneFact {
  /** 読み上げに使う名前 */
  label: string;
  value: ReactNode;
  /** 値の前に出す名前。値だけで分かる物（区分・状態）では省く */
  shownLabel?: string;
  /** 番号の書体にする */
  code?: boolean;
}

/** 見るだけの項目。詰めて並べる */
export function PaneFacts({ items }: { items: readonly PaneFact[] }) {
  return (
    <dl className={styles.facts}>
      {items.map((item) => (
        <div key={item.label} className={styles.fact}>
          <dt className={item.shownLabel ? undefined : "ui-visually-hidden"}>{item.shownLabel ?? item.label}</dt>
          <dd className={item.code ? styles.code : undefined}>{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}
