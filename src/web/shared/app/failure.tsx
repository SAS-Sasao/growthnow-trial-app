// API の失敗の出し方を 1 か所で決める。どこに何を出すかは screen/ErrorView.ts、閉じた後の戻り先は screen/ReturnTarget.ts の表による。
// 401 はログインへ（api.ts）、仮のパスワードはパスワード変更へ（api.ts）
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useLocation } from "react-router";
import { message, messageForCode, type MessageKind, type MessageValues } from "../messages";
import { Message } from "../parts/Message";
import { ORIGIN, wrongFields } from "../parts/returning";
import { of as shownOf, type ErrorCase, type NoticeKind } from "../screen/ErrorView";
import { RELOAD, of as returnOf } from "../screen/ReturnTarget";
import { NO_REPLY, NO_REPLY_TEXT } from "../screen/WaitLimit";
import { ApiError } from "./api";
import { isDirty } from "./dirty";
import { useNotify } from "./notify";
import { screenOf } from "./paths";
import { useSession } from "./session";

export type GuideKind = "forbidden" | "notfound" | "stopped";

export interface ScreenText {
  kind: MessageKind;
  text: string;
  /** 欄の下にも出すときの、その欄の API での名前 */
  field?: string;
}

export interface ReportOptions {
  /** 何をしたときの失敗か。省くと操作のボタン */
  on?: ErrorCase["on"];
  /** 画面を開いたときの読み込みの失敗（on: "open" と同じ） */
  load?: boolean;
  /** 画面が持つ文言（画面の設計の messages）。コードごと */
  texts?: Readonly<Record<string, ScreenText>>;
  values?: MessageValues;
  /** 戻り先が利用者区分で替わる画面（SC-22）で渡す */
  userType?: string;
}

interface Asked extends Pick<ReportOptions, "userType"> {
  kind: NoticeKind;
  text: string;
  id?: string;
  code: string | null;
  own: boolean;
  /** 欄の下にも出した */
  onField: boolean;
}

const GUIDES: Readonly<Record<string, GuideKind>> = { "MSG-C05": "forbidden", "MSG-C17": "stopped" };
/** どの画面でも同じ文で知らせる、表に無い失敗 */
const COMMON: Readonly<Record<string, ScreenText>> = { [NO_REPLY]: { kind: "エラー", text: NO_REPLY_TEXT } };
const RELOAD_LOSES = "読み直すと、入れた値は消えます";
const noticeKind = (kind: MessageKind): NoticeKind => (kind === "エラー" ? "エラー" : "注意");

export function useFailure() {
  const notify = useNotify();
  const { side } = useSession();
  const { pathname } = useLocation();
  const [guide, setGuide] = useState<GuideKind | null>(null);
  const [asked, setAsked] = useState<Asked | null>(null);
  const [stale, setStale] = useState(false);
  const [fields, setFields] = useState<Readonly<Record<string, string>>>({});

  // 欄の下に誤りが出た後に窓を出す（直す所は、画面に出ている誤りから並べる）
  const told = useRef<Asked | null>(null);
  useEffect(() => {
    if (!asked || told.current === asked) return;
    told.current = asked;
    const { kind, text, id, code, own, onField, userType } = asked;
    const wrong = onField || (code === "VALIDATION_ERROR" && !own) ? wrongFields() : [];
    const { to } = returnOf({
      kind,
      code,
      screen: screenOf(pathname, side) ?? "",
      before: ORIGIN,
      errors: wrong.map((w) => w.name),
      userType,
      own,
    });
    notify({
      kind,
      text,
      id,
      items: code === "VALIDATION_ERROR" && !own ? wrong.map((w) => w.text) : undefined,
      returnTo: to === null || to === ORIGIN ? undefined : to,
      onClose: to === RELOAD ? () => setStale(true) : undefined,
    });
  }, [asked, notify, pathname, side]);

  // 画面を離れたか。操作の途中で離れても、できたことは移った先で知らせる
  const gone = useRef(false);
  useEffect(() => {
    gone.current = false;
    return () => {
      gone.current = true;
    };
  }, []);

  const clear = useCallback(() => {
    setAsked(null);
    setStale(false);
    setFields({});
  }, []);

  /** 画面が決めた文を窓で出す */
  const show = useCallback(
    ({ kind, text }: ScreenText) => setAsked({ kind: noticeKind(kind), text, code: null, own: true, onField: false }),
    [],
  );

  const report = useCallback(
    (
      error: unknown,
      { load = false, on = load ? "open" : "action", texts = {}, values, userType }: ReportOptions = {},
    ) => {
      const code = error instanceof ApiError ? error.code : null;
      const own = code === null ? undefined : (texts[code] ?? COMMON[code]);
      const shown = shownOf({
        code,
        // 入力が残っている間は、後から届いた読み込みの失敗でも画面を替えない（入力が消える）
        on: on === "open" && isDirty(pathname) ? "action" : on,
        target: values?.対象 === undefined ? null : String(values.対象),
        own: code !== null && own ? { [code]: { id: code, kind: noticeKind(own.kind) } } : {},
      });
      if (shown.show === "login" || shown.show === "password") return;
      if (shown.show === "guide") {
        setGuide(GUIDES[shown.message] ?? "notfound");
        return;
      }
      const returned = error instanceof ApiError ? error.fields : {};
      const wrong = own?.field ? { ...returned, [own.field]: own.text } : returned;
      setFields(wrong);
      setAsked({
        kind: shown.kind,
        text: own?.text ?? (shown.message === "MSG-C17" ? message("MSG-C17") : messageForCode(code ?? "", values)).text,
        id: own ? undefined : shown.message,
        code,
        own: own !== undefined,
        onField: Object.keys(wrong).length > 0,
        userType,
      });
    },
    [pathname],
  );

  /** 保存はできたが、その後に最新の内容を読めなかったとき。done は保存できたことの文。窓は 1 つにし、画面は替えない */
  const unread = useCallback(
    (error: unknown, done: { text: string; target?: string }) => {
      const code = error instanceof ApiError ? error.code : null;
      const { show: place } = shownOf({ code, on: "action" });
      if (place === "login" || place === "password") return;
      // 離れた後は「読み直す」のボタンが無いので、できたことだけを知らせる
      if (gone.current) {
        notify({ kind: "完了", ...done });
        return;
      }
      const { id, kind, text } = message("MSG-C26");
      const saved = done.text.endsWith("。") ? done.text : `${done.text}。`;
      notify({
        kind: noticeKind(kind),
        id,
        text: saved + text,
        target: done.target,
        returnTo: RELOAD,
        onClose: () => setStale(true),
      });
    },
    [notify],
  );

  /** 画面の確認で誤りがあったとき */
  const invalid = useCallback(
    () =>
      setAsked({
        kind: "エラー",
        text: message("MSG-C09").text,
        id: "MSG-C09",
        code: "VALIDATION_ERROR",
        own: false,
        onField: true,
      }),
    [],
  );

  /** 直した欄の、サーバーが返した誤りだけを消す */
  const fix = useCallback((names: readonly string[]) => {
    setFields((now) =>
      names.some((name) => name in now)
        ? Object.fromEntries(Object.entries(now).filter(([name]) => !names.includes(name)))
        : now,
    );
  }, []);

  return useMemo(
    () => ({
      guide,
      fields,
      /** ほかの人が先に更新したか、保存の後に読み直せなかった。「読み直す」のボタンを出す */
      stale,
      clear,
      show,
      report,
      unread,
      invalid,
      fix,
      /** 画面の先頭に出す「読み直す」。登録の欄の見出しに出す画面では使わず、stale を見る */
      notice(reload: () => void): ReactNode {
        if (!stale) return undefined;
        return (
          <Message kind="注意" text={RELOAD_LOSES}>
            <button type="button" onClick={reload}>
              読み直す
            </button>
          </Message>
        );
      },
    }),
    [guide, fields, stale, clear, show, report, unread, invalid, fix],
  );
}
