// PA-07 メッセージ。画面の中の知らせ（Message）・消える知らせ（ToastRegion）・確認の窓（ConfirmDialog）
import { useCallback, useEffect, useId, useRef, useState, type ReactNode } from "react";
import type { MessageKind } from "../messages";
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
  kind: MessageKind;
  text: string;
  /** メッセージの番号（MSG-C16 など）。対象と合わせて、同じ知らせを 1 回にまとめる */
  id?: string;
  /** 対象の番号と名前 */
  target?: string;
  /** 直す所（入力の誤りの欄の名前。画面の並びの順） */
  items?: readonly string[];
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

export interface ConfirmDialogProps {
  open: boolean;
  title?: string;
  message: string;
  /** 対象の番号と名前 */
  target?: string;
  /** 起きることを書く（受注を取り消す） */
  confirmLabel: string;
  /** やめる側（取り消さない） */
  cancelLabel: string;
  /** 取り返せない操作の見た目にする */
  danger?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmDialog({ open, title = "確認", message, target, confirmLabel, cancelLabel, danger, onConfirm, onCancel }: ConfirmDialogProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const cancel = useRef<HTMLButtonElement>(null);
  const id = useId();

  useEffect(() => {
    const element = dialog.current;
    if (!open || !element) return;
    const opener = document.activeElement;
    element.showModal();
    cancel.current?.focus();
    return () => {
      element.close();
      if (opener instanceof HTMLElement && opener.isConnected) opener.focus();
    };
  }, [open]);

  return (
    <dialog
      ref={dialog}
      className={styles.dialog}
      aria-labelledby={`${id}-title`}
      aria-describedby={`${id}-message`}
      onCancel={(e) => {
        e.preventDefault();
        onCancel();
      }}
      onClose={() => {
        // ブラウザが自分で閉じたときも、画面の状態を合わせる
        if (open && !dialog.current?.open) onCancel();
      }}
    >
      {open && (
        <>
          <h2 className={styles.title} id={`${id}-title`}>
            {title}
          </h2>
          <p className={styles.body} id={`${id}-message`}>
            {message}
          </p>
          {target && <p className={styles.body}>{target}</p>}
          <div className={styles.buttons}>
            <button type="button" ref={cancel} onClick={onCancel}>
              {cancelLabel}
            </button>
            <button type="button" data-variant={danger ? "danger" : "primary"} onClick={onConfirm}>
              {confirmLabel}
            </button>
          </div>
        </>
      )}
    </dialog>
  );
}
