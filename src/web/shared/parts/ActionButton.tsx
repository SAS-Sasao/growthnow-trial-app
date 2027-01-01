// PA-22 登録の欄の中に置く、選んだ 1 件だけに使う操作のボタン。押せない理由はすぐ下に出す。キーは割り当てない
import { useId, useState } from "react";
import type { Action } from "./ActionBar";
import styles from "./DetailPane.module.css";
import { ConfirmDialog } from "./Message";

export function ActionButton({ action }: { action: Action }) {
  const id = useId();
  const [asking, setAsking] = useState(false);
  const { kind, label, onClick, confirm, disabledReason, busy, allowed } = action;
  if (allowed === false) return null;
  const press = () => {
    if (disabledReason || busy) return;
    if (confirm) setAsking(true);
    else onClick();
  };
  return (
    <>
      <button
        type="button"
        data-variant={kind === "danger" ? "danger" : undefined}
        aria-disabled={disabledReason || busy ? true : undefined}
        aria-describedby={disabledReason ? id : undefined}
        onClick={press}
      >
        {label}
      </button>
      {disabledReason && (
        <span id={id} className={styles.reason}>
          {disabledReason}
        </span>
      )}
      {confirm && asking && (
        <ConfirmDialog
          open
          {...confirm}
          danger={kind === "danger"}
          onCancel={() => setAsking(false)}
          onConfirm={() => {
            setAsking(false);
            onClick();
          }}
        />
      )}
    </>
  );
}
