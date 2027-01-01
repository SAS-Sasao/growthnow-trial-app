// 本人が入れる欄のまとまり（ログイン・パスワード）。Enter で主の操作を動かす。欄は縦 1 列
import type { FormEvent, ReactNode } from "react";
import { isComposing } from "./ime";
import styles from "./EntryForm.module.css";

export interface EntryFormProps {
  /** 欄のまとまりの名前（読み上げに使う） */
  label: string;
  onSubmit: () => void;
  /** 欄の上に置く見出し（システムの名前など） */
  heading?: ReactNode;
  /** 見出しのすぐ下に出す案内（仮のパスワード・申込を受け付けた） */
  notice?: ReactNode;
  /** このまとまりの中に置くボタンと入口。操作の帯を使う画面では省く */
  actions?: ReactNode;
  /** 操作の結果の文を置く場所。渡すと（null でも）高さ 60px を初めから空け、出ても箱の大きさを変えない */
  result?: ReactNode;
  /** 欄の下の案内（利用の時間など） */
  note?: ReactNode;
  children?: ReactNode;
}

export function EntryForm({ label, onSubmit, heading, notice, actions, result, note, children }: EntryFormProps) {
  const submit = (event: FormEvent) => {
    event.preventDefault();
    onSubmit();
  };
  return (
    <form
      className={styles.form}
      aria-label={label}
      noValidate
      onSubmit={submit}
      onKeyDown={(event) => {
        // 変換の確定の Enter では送らない。Ctrl+Enter は、操作の帯のある画面では止めずに帯へ渡し（帯が 1 回だけ送る）、
        // ボタンが箱の中にある画面（ログインの前）では受けない
        if (event.key === "Enter" && (isComposing(event) || (event.ctrlKey && actions))) event.preventDefault();
      }}
    >
      {heading && <div className={styles.heading}>{heading}</div>}
      {notice && <div className={styles.notice}>{notice}</div>}
      <div className={styles.fields}>
        {children}
        {/* ボタンが帯にある画面でも Enter で送れるようにする */}
        {!actions && <button type="submit" hidden />}
      </div>
      {actions && <div className={styles.actions}>{actions}</div>}
      {result !== undefined && <div className={styles.result}>{result}</div>}
      {note && <p className={styles.note}>{note}</p>}
    </form>
  );
}
