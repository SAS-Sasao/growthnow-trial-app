// 案 B（登録を一覧と別の画面にする。PA-22）の 1 枚。幅の全部を使い、中は区画のタブ（SectionTabs）か、じかに EntryGrid・EntrySplit を置く。
// 入力の欄の名前は、EntryGrid では欄の上、EntrySplit の右の欄では左の 170px の列に置く（PA-15）
import { useId, useRef, type ReactNode } from "react";
import { EMPTY } from "../format";
import styles from "./EntrySheet.module.css";

export interface EntrySheetProps {
  /** 選んだ 1 件の番号か「新規」。1 件だけの設定の画面では省く */
  no?: string;
  /** 1 件の名前（新しく登録する間は、区画の名前） */
  title: string;
  /** ほかの人が先に更新したときに渡す。見出しの右の端に「読み直す」を出す */
  onReload?: () => void;
  /** 見出しの右の端に出す案内。「読み直す」が出ている間は出さない */
  note?: ReactNode;
  children: ReactNode;
}

export function EntrySheet({ no, title, onReload, note, children }: EntrySheetProps) {
  const id = useId();
  const heading = useRef<HTMLHeadingElement>(null);
  return (
    <section className={styles.sheet} aria-labelledby={`${id}-title`} data-entry="" data-sheet="">
      <div className={styles.head}>
        <h2 ref={heading} id={`${id}-title`} tabIndex={-1}>
          {no && <span className={styles.number}>{no}</span>}
          <span className={styles.title} title={title}>{title}</span>
        </h2>
        {onReload ? (
          <>
            <span id={`${id}-reload`} className={styles.note}>読み直すと、入れた値は消えます</span>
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
          </>
        ) : (
          note && <span className={styles.note}>{note}</span>
        )}
      </div>
      {children}
    </section>
  );
}

/** 入力の欄の並び。誤りの文で高さを超えたときだけ、ここを送る */
export function EntryGrid({ columns = 3, children }: { columns?: 1 | 2 | 3 | 4; children: ReactNode }) {
  return (
    <div className={styles.body}>
      <div className={styles.grid} data-names="top" data-columns={columns}>{children}</div>
    </div>
  );
}

/** 2 列分より広く取る欄（名前・住所） */
export function EntryWide({ span, children }: { span: 2 | 3 | 4; children: ReactNode }) {
  return <div className={styles.wide} data-span={span}>{children}</div>;
}

/** 欄と同じ場所に出す、見るだけの値。入り切らない分は省き、重ねると全部を出す */
export function EntryFact({ label, value, code }: { label: string; value: ReactNode; code?: boolean }) {
  return (
    <dl className={styles.fact}>
      <dt>{label}</dt>
      <dd className={code ? styles.code : undefined} title={typeof value === "string" ? value : undefined}>{value || EMPTY}</dd>
    </dl>
  );
}

/** 左に表、右に入力の欄（幅 560px）。title は右の欄の見出し（選んだ納品先・新しい納品先） */
export function EntrySplit({ list, title, children }: { list: ReactNode; title: string; children: ReactNode }) {
  const id = useId();
  return (
    <div className={styles.split}>
      <div className={styles.list}>{list}</div>
      <section className={styles.side} aria-labelledby={id}>
        <h3 id={id}>{title}</h3>
        <div className={styles.sideBody} data-names="left">{children}</div>
      </section>
    </div>
  );
}
