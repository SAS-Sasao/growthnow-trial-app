// PA-20 ファイルの取り込み
import { useId, useRef, useState, type ReactNode } from "react";
import { formatQuantity } from "../format";
import { messageFromError, type CommonMessage } from "../messages";
import styles from "./FileImport.module.css";
import { Message } from "./Message";

export interface ImportResult {
  imported: number;
  processed: number;
  remaining: number;
}

export interface FileImportProps {
  label: string;
  onImport: (file: File) => Promise<ImportResult>;
  accept?: string;
  hint?: string;
  /** 失敗の文言の差し替え（共通メッセージから）。渡さなければ API のエラーのコードから引く */
  errorText?: (error: unknown) => string;
  /** 件数の下に足す中身（残った行の一覧など） */
  children?: ReactNode;
}

type State =
  | { kind: "idle" | "running" }
  | { kind: "done"; result: ImportResult }
  | { kind: "failed"; failure: Pick<CommonMessage, "kind" | "text"> };

export function FileImport({ label, onImport, accept, hint, errorText, children }: FileImportProps) {
  const id = useId();
  const busy = useRef(false);
  const [file, setFile] = useState<File | null>(null);
  const [state, setState] = useState<State>({ kind: "idle" });
  const running = state.kind === "running";

  const run = async () => {
    if (!file || busy.current) return;
    busy.current = true;
    setState({ kind: "running" });
    try {
      setState({ kind: "done", result: await onImport(file) });
    } catch (error) {
      const text = errorText?.(error);
      setState({ kind: "failed", failure: text ? { kind: "エラー", text } : messageFromError(error) });
    } finally {
      busy.current = false;
    }
  };

  return (
    <div className={styles.root}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      {hint && (
        <span id={`${id}-hint`} className={styles.hint}>
          {hint}
        </span>
      )}
      {/* ブラウザの言葉が出る元の欄は見せず、キーボードと読み上げには残す */}
      <input
        id={id}
        className={`ui-visually-hidden ${styles.input}`}
        type="file"
        accept={accept}
        disabled={running}
        aria-describedby={hint ? `${id}-hint` : undefined}
        onChange={(e) => {
          setFile(e.target.files?.[0] ?? null);
          setState({ kind: "idle" });
        }}
      />
      <label htmlFor={id} className={styles.choose}>
        ファイルを選ぶ
      </label>
      <p id={`${id}-name`}>{file ? `選んだファイル: ${file.name}` : "ファイルを選ぶと、取り込めるようになります。"}</p>
      <button type="button" aria-disabled={!file || running} aria-describedby={`${id}-name`} onClick={() => void run()}>
        取り込む
      </button>
      {running && <progress aria-label="取り込んでいます" />}
      <div role="status">
        {running && <p>取り込んでいます。</p>}
        {state.kind === "done" && (
          <dl className={styles.counts}>
            <div>
              <dt>取り込んだ件数</dt>
              <dd>{formatQuantity(state.result.imported, "件")}</dd>
            </div>
            <div>
              <dt>処理した件数</dt>
              <dd>{formatQuantity(state.result.processed, "件")}</dd>
            </div>
            <div>
              <dt>残った件数</dt>
              <dd>{formatQuantity(state.result.remaining, "件")}</dd>
            </div>
          </dl>
        )}
      </div>
      {state.kind === "failed" && <Message kind={state.failure.kind} text={state.failure.text} />}
      {children}
    </div>
  );
}
