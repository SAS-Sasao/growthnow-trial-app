// 案 B（登録を一覧と別の画面にする。PA-22）の 1 枚。幅の全部を使い、中は区画のタブ（SectionTabs）か、じかに EntryGrid・EntrySplit を置く。
// 入力の欄の名前は、EntryGrid では欄の上、EntrySplit の右の欄では左の 170px の列に置く（PA-15）
import { useEffect, useId, useRef, type ReactNode } from "react";
import { EMPTY } from "../format";
import styles from "./EntrySheet.module.css";

export interface EntrySheetProps {
  /** 選んだ 1 件の番号か「新規」。1 件だけの設定の画面では省く */
  no?: string;
  /** 1 件の名前（新しく登録する間は、区画の名前）。見出しの行を置かない画面では省き、label を渡す */
  title?: string;
  /** 見出しの行が無いときの、読み上げの名前 */
  label?: string;
  /** ほかの人が先に更新したときに渡す。見出しの右の端に「読み直す」を出す */
  onReload?: () => void;
  /** 見出しの右の端に出す案内。「読み直す」が出ている間は出さない */
  note?: ReactNode;
  children: ReactNode;
}

/** 見出しと、その右の端の「読み直す」か案内 */
function Head({
  as: Tag,
  no,
  title,
  onReload,
  note,
}: Pick<EntrySheetProps, "no" | "onReload" | "note"> & { as: "h2" | "h3"; title: string }) {
  const id = useId();
  const heading = useRef<HTMLHeadingElement>(null);
  return (
    <div className={Tag === "h2" ? styles.head : styles.band}>
      <Tag ref={heading} tabIndex={-1}>
        {no && <span className={styles.number}>{no}</span>}
        <span className={styles.title} title={title}>
          {title}
        </span>
      </Tag>
      {onReload ? (
        <>
          <span id={id} className={styles.note}>
            読み直すと、入れた値は消えます
          </span>
          <button
            type="button"
            aria-describedby={id}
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
  );
}

export function EntrySheet({ no, title, label, onReload, note, children }: EntrySheetProps) {
  return (
    <section
      className={styles.sheet}
      aria-label={title === undefined ? label : [no, title].filter(Boolean).join(" ")}
      data-entry=""
      data-sheet=""
    >
      {title !== undefined && <Head as="h2" no={no} title={title} onReload={onReload} note={note} />}
      {children}
    </section>
  );
}

/** 入力の欄の並び。after は欄の下に添える 1 行。誤りの文で高さを超えたときだけ、ここを送る */
export function EntryGrid({
  columns = 3,
  after,
  children,
}: {
  columns?: 1 | 2 | 3 | 4;
  after?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className={styles.body}>
      <div className={styles.grid} data-names="above" data-columns={columns}>
        {children}
      </div>
      {after && <p className={styles.after}>{after}</p>}
    </div>
  );
}

/** 2 列分より広く取る欄（名前・住所） */
export function EntryWide({ span, children }: { span: 2 | 3 | 4; children: ReactNode }) {
  return (
    <div className={styles.wide} data-span={span}>
      {children}
    </div>
  );
}

/** 欄と同じ場所に出す、見るだけの値。入り切らない分は省き、重ねると全部を出す */
export function EntryFact({ label, value, code }: { label: string; value: ReactNode; code?: boolean }) {
  return (
    <dl className={styles.fact}>
      <dt>{label}</dt>
      <dd className={code ? styles.code : undefined} title={typeof value === "string" ? value : undefined}>
        {value || EMPTY}
      </dd>
    </dl>
  );
}

const FIELDS = "input:not([type=hidden], :disabled), select:not(:disabled), textarea:not(:disabled)";

export interface EntrySplitProps {
  list: ReactNode;
  /** 右の欄の見出し（選んだ納品先・新しい納品先） */
  title: string;
  /** 選んだ行。替わると右の欄の見出しへ移る */
  row?: string;
  /** 新しく入れる操作をした回数。増えるたびに最初の欄へ移る */
  newCount?: number;
  children: ReactNode;
}

/** 左に表、右に入力の欄（幅 560px） */
export function EntrySplit({ list, title, row, newCount = 0, children }: EntrySplitProps) {
  const id = useId();
  const heading = useRef<HTMLHeadingElement>(null);
  const body = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!row) return;
    body.current?.scrollTo(0, 0);
    heading.current?.focus();
  }, [row]);
  useEffect(() => {
    if (newCount > 0) body.current?.querySelector<HTMLElement>(FIELDS)?.focus();
  }, [newCount]);
  return (
    <div className={styles.split}>
      <div className={styles.list}>{list}</div>
      <section className={styles.side} aria-labelledby={id}>
        <h3 ref={heading} id={id} tabIndex={-1}>
          {title}
        </h3>
        <div ref={body} className={styles.sideBody} data-names="left">
          {children}
        </div>
      </section>
    </div>
  );
}

/** 左に入力の欄、右に見るだけの表。表が 2 つなら上下に分ける */
export function EntryAside({
  items,
  children,
}: {
  items: readonly { title: string; body: ReactNode }[];
  children: ReactNode;
}) {
  return (
    <div className={styles.split}>
      {children}
      <div className={styles.aside}>
        {items.map((item) => (
          <section key={item.title} aria-label={item.title}>
            <h3>{item.title}</h3>
            {item.body}
          </section>
        ))}
      </div>
    </div>
  );
}

/** 帯の見出しの区画（EntryBand）を、左右の列（EntryColumn）に積む */
export function EntryColumns({ children }: { children: ReactNode }) {
  return (
    <div className={`${styles.body} ${styles.columns}`} data-names="above">
      {children}
    </div>
  );
}

export function EntryColumn({ children }: { children: ReactNode }) {
  return <div className={styles.column}>{children}</div>;
}

export function EntryBand({
  title,
  onReload,
  note,
  children,
}: {
  title: string;
  onReload?: () => void;
  note?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className={styles.column} aria-label={title}>
      <Head as="h3" title={title} onReload={onReload} note={note} />
      {children}
    </section>
  );
}

/** 1 行に 2 つ並べる短い欄 */
export function EntryPair({ children }: { children: ReactNode }) {
  return <div className={styles.pair}>{children}</div>;
}
