// PA-08 同時に操作したときの扱い。入力は画面の状態に残り、この知らせは消さない
import { useCallback, useRef, useState } from "react";
import { messageForCode } from "../messages";
import { Message } from "./Message";

export type ConflictCode = "VERSION_CONFLICT" | "LOCK_TIMEOUT" | "DUPLICATE_REQUEST" | "IDEMPOTENCY_KEY_MISMATCH";

/** 版の食い違いは、読み直す操作を必ず渡す */
export type ConflictNoticeProps =
  | { code?: "VERSION_CONFLICT"; onReload: () => void }
  | { code: Exclude<ConflictCode, "VERSION_CONFLICT">; onReload?: () => void };

export function ConflictNotice({ code = "VERSION_CONFLICT", onReload }: ConflictNoticeProps) {
  const { kind, text } = messageForCode(code);
  const reloadable = code === "VERSION_CONFLICT" || code === "IDEMPOTENCY_KEY_MISMATCH";
  return (
    <Message kind={kind} text={text}>
      {reloadable && onReload && (
        <button type="button" onClick={onReload}>
          読み直す
        </button>
      )}
    </Message>
  );
}

/** 処理が終わるまで、同じ操作を 1 回だけ受け付ける。action は終わりを Promise で返す */
export function useSubmitOnce<A extends unknown[]>(action: (...args: A) => unknown) {
  const running = useRef(false);
  const [busy, setBusy] = useState(false);
  const submit = useCallback(
    async (...args: A): Promise<void> => {
      if (running.current) return;
      running.current = true;
      setBusy(true);
      try {
        await action(...args);
      } finally {
        running.current = false;
        setBusy(false);
      }
    },
    [action],
  );
  return { submit, busy };
}
