// PA-01 操作の帯。並びは主・通常・取り返せない・戻る。Ctrl+Enter で主、Esc で戻る
import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { ConfirmDialog } from "./Message";
import styles from "./ActionBar.module.css";

export interface ActionConfirm {
  title?: string;
  message: string;
  confirmLabel: string;
  cancelLabel: string;
}

/** 検索条件の区画の操作。キーの帯の F3 と F4 に当てる */
export interface SearchKeys {
  search?: () => void;
  clear?: () => void;
}

interface ActionBase {
  id: string;
  /** 起きることを書く（受注を登録） */
  label: string;
  /** キーの帯に出す短い言い方（登録）。読み上げの名前は label のまま */
  short?: string;
  /** 新しく入れる操作に付ける。主な操作（F9）と戻る（Esc）は kind で決まる */
  fkey?: "F2";
  onClick: () => void;
  /** 値があるときは押せない。理由の文を帯に出す */
  disabledReason?: string;
  /** 処理の途中は二度押せないようにする */
  busy?: boolean;
  /** false の操作は出さない。見え方だけで、権限は API が確かめる */
  allowed?: boolean;
}

/** 取り返せない操作は確認の文を必ず持つ */
export type Action = ActionBase &
  ({ kind: "primary" | "normal" | "back"; confirm?: ActionConfirm } | { kind: "danger"; confirm: ActionConfirm });

const ORDER: Readonly<Record<Action["kind"], number>> = { primary: 0, normal: 1, danger: 2, back: 3 };

/** tools は、通常の操作の並びに置く部品（CSV と PDF の出力） */
export function ActionBar({ actions, tools }: { actions: readonly Action[]; tools?: ReactNode }) {
  const id = useId();
  const [asking, setAsking] = useState<string | null>(null);
  const shown = actions.filter((a) => a.allowed !== false).sort((a, b) => ORDER[a.kind] - ORDER[b.kind]);
  const pending = shown.find((a) => a.id === asking);
  // 押せない理由が同じ操作は、文を 1 つにまとめて同じ文を指す
  const reasons = [...new Set(shown.flatMap((a) => a.disabledReason ?? []))];
  const reasonId = (reason: string) => `${id}-reason-${reasons.indexOf(reason)}`;

  const press = (action: Action) => {
    if (action.disabledReason || action.busy) return;
    if (action.confirm) setAsking(action.id);
    else action.onClick();
  };

  const keys = useRef<(e: KeyboardEvent) => void>(() => {});
  keys.current = (e) => {
    // 部品が先に使ったキーと、かなの変換の途中、窓が開いている間は動かさない
    if (e.defaultPrevented || e.isComposing || e.repeat || document.querySelector("dialog[open]")) return;
    const kind = e.key === "Enter" && e.ctrlKey ? "primary" : e.key === "Escape" ? "back" : null;
    const action = shown.find((a) => a.kind === kind);
    if (!action) return;
    e.preventDefault();
    press(action);
  };
  useEffect(() => {
    const listener = (e: KeyboardEvent) => keys.current(e);
    document.addEventListener("keydown", listener);
    return () => document.removeEventListener("keydown", listener);
  }, []);

  const item = (a: Action) => (
        <span key={a.id} className={a.kind === "back" ? styles.back : styles.item}>
          <button
            type="button"
            data-variant={a.kind === "primary" || a.kind === "danger" ? a.kind : undefined}
            aria-disabled={a.disabledReason || a.busy ? true : undefined}
            aria-describedby={a.disabledReason ? reasonId(a.disabledReason) : undefined}
            aria-keyshortcuts={a.kind === "primary" ? "Control+Enter" : a.kind === "back" ? "Escape" : undefined}
            onClick={() => press(a)}
          >
            {a.label}
          </button>
        </span>
  );

  return (
    <div className={styles.bar} role="group" aria-label="操作">
      {shown.filter((a) => ORDER[a.kind] <= ORDER.normal).map(item)}
      {tools}
      {shown.filter((a) => ORDER[a.kind] > ORDER.normal).map(item)}
      {reasons.map((reason) => (
        <span key={reason} className={styles.reason} id={reasonId(reason)}>
          {reason}
        </span>
      ))}
      {pending?.confirm && (
        <ConfirmDialog
          open
          {...pending.confirm}
          danger={pending.kind === "danger"}
          onCancel={() => setAsking(null)}
          onConfirm={() => {
            setAsking(null);
            pending.onClick();
          }}
        />
      )}
    </div>
  );
}
