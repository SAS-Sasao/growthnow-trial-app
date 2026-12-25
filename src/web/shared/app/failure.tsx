// API の失敗の出し方を 1 か所で決める。
// 401 はログインへ（api.ts）、仮のパスワードはパスワード変更へ（api.ts）、403・404 はその場で SC-33、
// 読み込みの想定外の失敗も SC-33。操作の想定外の失敗は入力を残して知らせ、版の食い違いと混み合いは同時操作の部品
import { useCallback, useMemo, useState, type ReactNode } from "react";
import { message, messageForCode, type MessageKind, type MessageValues } from "../messages";
import { ConflictNotice, type ConflictCode } from "../parts/Concurrency";
import { Message } from "../parts/Message";
import { ApiError } from "./api";

export type GuideKind = "forbidden" | "notfound" | "stopped";

export interface ScreenText {
  kind: MessageKind;
  text: string;
}

export interface ReportOptions {
  /** 読み込み（画面を開く・探す）の失敗 */
  load?: boolean;
  /** 画面が持つ文言（画面の設計の messages）。コードごと */
  texts?: Readonly<Record<string, ScreenText>>;
  values?: MessageValues;
}

const CONFLICTS = ["VERSION_CONFLICT", "LOCK_TIMEOUT", "DUPLICATE_REQUEST", "IDEMPOTENCY_KEY_MISMATCH"];

type Shown = { conflict: ConflictCode } | { message: ScreenText };

export function useFailure() {
  const [guide, setGuide] = useState<GuideKind | null>(null);
  const [shown, setShown] = useState<Shown | null>(null);
  const [fields, setFields] = useState<Readonly<Record<string, string>>>({});

  const clear = useCallback(() => {
    setShown(null);
    setFields({});
  }, []);

  const show = useCallback((text: ScreenText) => setShown({ message: text }), []);

  const report = useCallback((error: unknown, { load = false, texts = {}, values }: ReportOptions = {}) => {
    const code = error instanceof ApiError ? error.code : "INTERNAL_ERROR";
    if (code === "UNAUTHENTICATED" || code === "PASSWORD_CHANGE_REQUIRED") return;
    setFields(error instanceof ApiError ? error.fields : {});
    if (texts[code]) setShown({ message: texts[code] });
    else if (code === "FORBIDDEN") setGuide("forbidden");
    else if (code === "NOT_FOUND") setGuide("notfound");
    else if (load && code === "INTERNAL_ERROR") setGuide("stopped");
    else if (CONFLICTS.includes(code)) setShown({ conflict: code as ConflictCode });
    else setShown({ message: messageForCode(code, values) });
  }, []);

  /** 画面の確認で誤りがあったとき */
  const invalid = useCallback(() => setShown({ message: message("MSG-C09") }), []);

  return useMemo(
    () => ({
      guide,
      fields,
      clear,
      show,
      report,
      invalid,
      /** 画面の上に残す知らせ。reload は版の食い違いの読み直し */
      notice(reload: () => void): ReactNode {
        if (!shown) return undefined;
        if ("conflict" in shown) return <ConflictNotice code={shown.conflict} onReload={reload} />;
        return <Message kind={shown.message.kind} text={shown.message.text} />;
      },
    }),
    [guide, fields, shown, clear, show, report, invalid],
  );
}
