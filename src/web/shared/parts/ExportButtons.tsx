// PA-13 CSV と PDF の出力
import { useId, useRef, useState } from "react";
import { message, messageFromError, type CommonMessage, type MessageValues } from "../messages";
import { SYMBOLS } from "../symbols";
import styles from "./ExportButtons.module.css";
import { Progress } from "./Loading";
import { Message } from "./Message";

export type ExportFormat = "csv" | "pdf";

/** onExport が API のエラーを受けたときに投げる形 */
export interface ExportFailure {
  /** API のエラーのコード */
  code: string;
  /** 共通メッセージの差し込み（対象・上限など）。渡した値が部品の既定より先 */
  values?: MessageValues;
}

export interface ExportButtonsProps {
  /** 出すものの名前。共通メッセージの {対象}（受注一覧など） */
  subject: string;
  /** 出せたときの知らせの {対象}。省くと subject */
  doneSubject?: string;
  /** 今の条件で出す。操作の記録は受けた側（API）が残す */
  onExport: (
    format: ExportFormat,
    signal: AbortSignal,
    onProgress: (value: number, max: number) => void,
  ) => Promise<void>;
  formats?: readonly ExportFormat[];
  /** ボタンの文言を画面の設計のとおりにする（省くと「CSV を出す」）。label より先 */
  labels?: Partial<Record<ExportFormat, string>>;
  /** ボタンを「{label}の CSV を出す」にする（1 つの画面に出力が複数あるとき） */
  label?: string;
  /** 今の条件の件数。CSV の上限を超えるときは CSV を押せない */
  total?: number;
  csvMax?: number;
  /** 上限の知らせの {対象}（出荷 など）。省くと subject */
  limitSubject?: string;
  /** 上限の知らせの文の差し替え */
  limitText?: string;
}

type State =
  | { kind: "idle" }
  | { kind: "running" | "done" | "canceled"; format: ExportFormat; progress?: { value: number; max: number } }
  | { kind: "failed"; failure: Pick<CommonMessage, "kind" | "text"> };

export function ExportButtons({
  subject,
  doneSubject,
  onExport,
  formats = ["csv", "pdf"],
  labels,
  label,
  total,
  csvMax = 60000,
  limitSubject,
  limitText,
}: ExportButtonsProps) {
  const id = useId();
  const controller = useRef<AbortController | null>(null);
  const [state, setState] = useState<State>({ kind: "idle" });
  const over = total !== undefined && total > csvMax && formats.includes("csv");
  const running = state.kind === "running";
  const limitMessage = (values: MessageValues = {}) => ({
    kind: "注意" as const,
    text: limitText ?? message("MSG-C08", { 対象: limitSubject ?? subject, 上限: csvMax, ...values }).text,
  });

  /** コードが分かれば共通の文（期限切れ・権限なしなど）、分からなければ「出せなかった」 */
  const failureOf = (error: unknown): Pick<CommonMessage, "kind" | "text"> => {
    const { code, values } = (error ?? {}) as Partial<ExportFailure>;
    if (code === "RESULT_LIMIT_OVER") return limitMessage(values);
    return messageFromError(error, { 対象: subject, ...values }, "MSG-C15");
  };

  const run = async (format: ExportFormat) => {
    if (controller.current || (format === "csv" && over)) return;
    const own = new AbortController();
    controller.current = own;
    setState({ kind: "running", format });
    try {
      await onExport(format, own.signal, (value, max) => {
        if (!own.signal.aborted && controller.current === own)
          setState({ kind: "running", format, progress: { value, max } });
      });
      setState({ kind: own.signal.aborted ? "canceled" : "done", format });
    } catch (error) {
      setState(own.signal.aborted ? { kind: "canceled", format } : { kind: "failed", failure: failureOf(error) });
    } finally {
      controller.current = null;
    }
  };

  return (
    <div className={styles.root}>
      {formats.map((format) => {
        const blocked = format === "csv" && over;
        return (
          <button
            key={format}
            type="button"
            aria-disabled={running || blocked}
            aria-describedby={blocked ? `${id}-over` : undefined}
            onClick={() => void run(format)}
          >
            {labels?.[format] ?? `${label ? `${label}の ` : ""}${format.toUpperCase()} を出す`}
          </button>
        );
      })}
      {state.kind === "running" ? (
        <Progress
          label={`${subject}の ${state.format.toUpperCase()} を出しています。`}
          value={state.progress?.value}
          max={state.progress?.max}
          onCancel={() => controller.current?.abort()}
        />
      ) : (
        <span role="status" className={state.kind === "done" ? styles.done : undefined}>
          {state.kind === "done" && `${SYMBOLS.完了} ${message("MSG-C18", { 対象: doneSubject ?? subject }).text}`}
          {state.kind === "canceled" && "出力を中止しました。"}
        </span>
      )}
      {state.kind === "failed" && <Message kind={state.failure.kind} text={state.failure.text} />}
      {over && (
        <span id={`${id}-over`}>
          <Message {...limitMessage()} />
        </span>
      )}
    </div>
  );
}
