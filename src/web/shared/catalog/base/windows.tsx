// PA-23 メッセージの窓の見本。値はすべて架空
import { useState } from "react";
import { NotifyProvider, useNotify } from "../../app/notify";
import { message, messageForCode } from "../../messages";
import { TextField } from "../../parts/Fields";
import { ConfirmDialog, type WindowNote } from "../../parts/Message";
import { wrongFields } from "../../parts/returning";
import styles from "../Catalog.module.css";

const DONE: WindowNote = {
  kind: "完了",
  text: message("MSG-C13", { 対象: "受注" }).text,
  target: "000000000120（架空中央病院）",
};
const CAUTION: WindowNote = { kind: "注意", text: messageForCode("DUPLICATE_REQUEST").text };
const ERROR: WindowNote = { kind: "エラー", text: message("MSG-C17").text };
const NAMES = ["欄 1", "欄 2", "欄 3", "欄 4", "欄 5", "欄 6", "欄 7"];

function Windows() {
  const notify = useNotify();
  const [count, setCount] = useState(0);
  const [asking, setAsking] = useState(false);
  const [answer, setAnswer] = useState("");
  const [showErrors, setShowErrors] = useState(false);
  const show = (...notes: WindowNote[]) => {
    setCount((n) => n + 1);
    notes.forEach(notify);
  };
  const answered = (text: string) => {
    setAsking(false);
    setAnswer(text);
  };
  return (
    <>
      <section className={styles.section}>
        <h2>操作の返事</h2>
        <p>閉じるまで残ります。Enter か Esc で閉じ、元のボタンへ戻ります。</p>
        <div className={styles.row}>
          <button type="button" onClick={() => show(DONE)}>
            完了を出す
          </button>
          <button type="button" onClick={() => show(ERROR)}>
            エラーを出す
          </button>
          <button type="button" onClick={() => show(CAUTION)}>
            注意を出す
          </button>
          <button type="button" onClick={() => show(DONE, CAUTION, ERROR, ERROR)}>
            4 つを重ねて出す
          </button>
        </div>
        <p>
          窓を出した回数: <span data-testid="opened-count">{count}</span>
        </p>
      </section>
      <section className={styles.section}>
        <h2>確認</h2>
        <button type="button" onClick={() => setAsking(true)}>
          確認を出す
        </button>
        <p>
          答え: <output data-testid="answer">{answer}</output>
        </p>
      </section>
      <section className={styles.section} data-entry>
        <h2>入力の誤り</h2>
        {NAMES.map((name) => (
          <TextField key={name} label={name} required showErrors={showErrors} value="" onChange={() => {}} />
        ))}
        <button
          type="button"
          onClick={() => {
            setShowErrors(true);
            window.setTimeout(() => {
              const wrong = wrongFields();
              show({
                kind: "エラー",
                text: message("MSG-C09").text,
                items: wrong.map((w) => w.text),
                returnTo: wrong[0]?.name,
              });
            });
          }}
        >
          誤りを出す
        </button>
      </section>
      <ConfirmDialog
        open={asking}
        danger
        message={message("MSG-C11", { 対象: "受注", 番号: "000000000120" }).text}
        confirmLabel="はい（取り消す）"
        cancelLabel="いいえ（取り消さない）"
        onCancel={() => answered("いいえ")}
        onConfirm={() => answered("はい")}
      />
    </>
  );
}

export function MessageWindowSample() {
  return (
    <NotifyProvider>
      <Windows />
    </NotifyProvider>
  );
}
