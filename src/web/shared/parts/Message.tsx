// PA-07 その場の知らせ（Message）と、PA-23 メッセージの窓（MessageWindow）・確認の窓（ConfirmDialog）
import { useCallback, useEffect, useId, useLayoutEffect, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import type { MessageKind } from "../messages";
import { error_items, press, view, type WindowButton, type WindowKind } from "../screen/MessageWindow";
import { holdEnter, returnTo } from "./returning";
import { SYMBOLS } from "../symbols";
import styles from "./Message.module.css";

export interface MessageProps {
  kind: MessageKind;
  text: string;
  /** 次にする操作（読み直す など） */
  children?: ReactNode;
  onClose?: () => void;
  "data-testid"?: string;
}

export function Message({ kind, text, children, onClose, "data-testid": testId }: MessageProps) {
  // 読み上げの領域を先に置き、中の文は後から足す（中身ごと現れると読まれないことがある）
  const [filled, setFilled] = useState(false);
  useEffect(() => setFilled(true), []);
  return (
    <div className={styles.message} data-kind={kind} data-testid={testId} role={kind === "エラー" ? "alert" : "status"}>
      {filled && (
        <>
          <span className={styles.kind}>
            <span aria-hidden="true">{SYMBOLS[kind]}</span> {kind}
          </span>
          <span className={styles.text}>{text}</span>
        </>
      )}
      {children}
      {onClose && (
        <button type="button" onClick={onClose}>
          閉じる
        </button>
      )}
    </div>
  );
}

/** 知らせの口（PA-23）。ボタンかキーで動かした操作の返事を出す */
export interface WindowNote {
  kind: Exclude<WindowKind, "確認">;
  text: string;
  /** メッセージの番号（MSG-C16 など）。対象と合わせて、同じ知らせを 1 回にまとめる */
  id?: string;
  /** 対象の番号と名前 */
  target?: string;
  /** 直す所（欄の下に出す文。画面の並びの順） */
  items?: readonly string[];
  /** 閉じた後の戻り先の名前（欄の名前かボタンの文字）。省くと元の所 */
  returnTo?: string;
  /** 閉じた後にすること（ほかの画面へ移る など） */
  onClose?: () => void;
}

export interface Toast {
  id: number | string;
  kind: MessageKind;
  text: string;
}

const DONE_DURATION_MS = 5000;

function ToastItem({ toast, onDismiss }: { toast: Toast; onDismiss: (id: Toast["id"]) => void }) {
  const dismiss = useRef(onDismiss);
  dismiss.current = onDismiss;
  const temporary = toast.kind === "完了";
  useEffect(() => {
    if (!temporary) return;
    const timer = window.setTimeout(() => dismiss.current(toast.id), DONE_DURATION_MS);
    return () => window.clearTimeout(timer);
  }, [temporary, toast.id]);
  return (
    <Message
      kind={toast.kind}
      text={toast.text}
      // 消える知らせにだけ印を付ける（残る知らせと区別する）
      data-testid={temporary ? "toast" : undefined}
      onClose={temporary ? undefined : () => onDismiss(toast.id)}
    />
  );
}

/** 画面の右上に重ねる。完了は 5 秒で消え、ほかは閉じるまで残る */
export function ToastRegion({ toasts, onDismiss }: { toasts: readonly Toast[]; onDismiss: (id: Toast["id"]) => void }) {
  return (
    <div className={styles.region}>
      {toasts.map((t) => (
        <ToastItem key={t.id} toast={t} onDismiss={onDismiss} />
      ))}
    </div>
  );
}

export function useToasts() {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const next = useRef(0);
  const show = useCallback((message: { kind: MessageKind; text: string }) => {
    next.current += 1;
    const id = next.current;
    setToasts((list) => [...list, { id, kind: message.kind, text: message.text }]);
  }, []);
  const dismiss = useCallback((id: Toast["id"]) => {
    setToasts((list) => list.filter((t) => t.id !== id));
  }, []);
  return { toasts, show, dismiss };
}

export interface MessageWindowProps {
  kind: WindowKind;
  text: string;
  target?: string;
  items?: readonly string[];
  /** キーの説明 */
  hint: string;
  /** 確認のボタンの文字 */
  labels?: { いいえ: string; はい: string };
  /** 取り返せない操作の見た目にする */
  danger?: boolean;
  onAnswer: (answer: WindowButton) => void;
}

/** メッセージの窓。置いている間だけ開く。全部の知らせと確認がこれを通る */
export function MessageWindow({ kind, text, target, items = [], hint, labels, danger, onAnswer }: MessageWindowProps) {
  const id = useId();
  const dialog = useRef<HTMLDialogElement>(null);
  const chosen = useRef<HTMLButtonElement>(null);
  const { heading, role, buttons, focus } = view(kind);
  const listed = error_items(items);
  const lines = [...listed.items, ...(listed.more ? [listed.more] : [])];

  useLayoutEffect(() => {
    const element = dialog.current;
    if (!element) return;
    element.showModal();
    chosen.current?.focus();
    return () => element.close();
  }, []);

  const keys = useRef<(e: KeyboardEvent) => void>(() => {});
  keys.current = (e) => {
    if (!["Enter", "Escape", "Tab", "ArrowLeft", "ArrowRight"].includes(e.key)) return;
    e.preventDefault();
    e.stopPropagation();
    const at = document.activeElement?.getAttribute("data-answer") as WindowButton | null | undefined;
    const next = press({ kind, focus: at ?? focus }, { key: e.key, repeat: e.repeat });
    if (next.answer === null) dialog.current?.querySelector<HTMLElement>(`[data-answer="${next.focus}"]`)?.focus();
    else {
      if (e.key === "Enter") holdEnter();
      onAnswer(next.answer);
    }
  };
  useEffect(() => {
    // 窓の中の字を押して焦点が外れた後も受けるように、文書の全体で聞く
    const listener = (e: KeyboardEvent) => keys.current(e);
    document.addEventListener("keydown", listener, true);
    return () => document.removeEventListener("keydown", listener, true);
  }, []);

  const quit = buttons[0];
  return (
    <dialog
      ref={dialog}
      role={role}
      className={styles.window}
      data-kind={kind}
      aria-labelledby={`${id}-title`}
      aria-describedby={`${id}-body`}
      onCancel={(e) => {
        e.preventDefault();
        onAnswer(quit);
      }}
      onClose={() => {
        // ブラウザが自分で閉じたときも、画面の状態を合わせる
        if (dialog.current && !dialog.current.open) onAnswer(quit);
      }}
    >
      <h2 className={styles.heading} id={`${id}-title`}>
        {heading}
      </h2>
      <div className={styles.body} id={`${id}-body`}>
        <p>{text}</p>
        {lines.length > 0 && (
          <ul>
            {lines.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        )}
        {target && <p>{target}</p>}
      </div>
      <div className={styles.buttons}>
        {buttons.map((button) => (
          <button
            key={button}
            type="button"
            ref={button === focus ? chosen : undefined}
            data-answer={button}
            data-variant={button === "いいえ" ? undefined : button === "はい" && danger ? "danger" : "primary"}
            onClick={() => onAnswer(button)}
          >
            {button === "閉じる" ? button : (labels?.[button] ?? button)}
          </button>
        ))}
      </div>
      <p className={styles.keys}>{hint}</p>
    </dialog>
  );
}

// 確認の窓が開いている数。知らせは、確認に答えるまで待つ（窓は同時に 1 つだけ）
let asking = 0;
const watchers = new Set<() => void>();
const count = (change: number) => {
  asking += change;
  for (const tell of watchers) tell();
};
const watch = (tell: () => void) => {
  watchers.add(tell);
  return () => void watchers.delete(tell);
};
export const useAsking = (): boolean => useSyncExternalStore(watch, () => asking > 0);

const ASK_HINT = "左右のキーで選び Enter で決めます。初めは「いいえ」。Esc は「いいえ」です。";

export interface ConfirmDialogProps {
  open: boolean;
  message: string;
  /** 対象の番号と名前 */
  target?: string;
  /** はい（取り消す） */
  confirmLabel: string;
  /** いいえ（取り消さない） */
  cancelLabel: string;
  /** 取り返せない操作の見た目にする */
  danger?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmDialog({ open, ...ask }: ConfirmDialogProps) {
  return open ? <Asking {...ask} /> : null;
}

function Asking({ message, target, confirmLabel, cancelLabel, danger, onConfirm, onCancel }: Omit<ConfirmDialogProps, "open">) {
  useLayoutEffect(() => {
    count(1);
    return () => count(-1);
  }, []);
  return (
    <MessageWindow
      kind="確認"
      text={message}
      target={target}
      hint={ASK_HINT}
      labels={{ いいえ: cancelLabel, はい: confirmLabel }}
      danger={danger}
      onAnswer={(answer) => {
        if (answer === "はい") return onConfirm();
        onCancel();
        // 窓が消えてから戻る
        window.setTimeout(() => {
          if (!document.querySelector("dialog[open]")) returnTo();
        });
      }}
    />
  );
}
