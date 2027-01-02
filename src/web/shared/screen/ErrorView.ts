// PA-07・08・23 サーバーのエラーの出し方（MD-31）。表の正は画面一覧の「サーバーのエラーと出し方」
export type Place = "window" | "list" | "field" | "guide" | "login" | "password";
export type NoticeKind = "エラー" | "注意";

export interface ErrorCase {
  /** 表に無いコードと、返事が無いとき（null）は想定外の失敗にする */
  code: string | null;
  /** 操作のボタンを押した・探した・画面を開いた・入力の途中 */
  on: "action" | "search" | "open" | "input";
  /** メッセージの {対象} に入れる名前。欄の下に出すときは欄の名前 */
  target?: string | null;
  /** その画面のメッセージ */
  own?: Readonly<Record<string, { id: string; kind: NoticeKind }>>;
}

export interface ErrorShown {
  show: Place;
  kind: NoticeKind;
  /** メッセージの番号 */
  message: string;
  target: string | null;
  /** 文を下にも出す欄 */
  field: string | null;
}

export const SERVER_ERRORS: Readonly<Record<string, { messages: readonly string[]; shows: readonly string[] }>> = {
  VALIDATION_ERROR: { messages: ["MSG-C09"], shows: ["エラーの窓", "欄の下"] },
  VERSION_CONFLICT: { messages: ["MSG-C01"], shows: ["エラーの窓"] },
  LOCK_TIMEOUT: { messages: ["MSG-C02"], shows: ["エラーの窓"] },
  DUPLICATE_REQUEST: { messages: ["MSG-C03"], shows: ["注意の窓"] },
  IDEMPOTENCY_KEY_MISMATCH: { messages: ["MSG-C04"], shows: ["エラーの窓"] },
  DUPLICATE_KEY: { messages: ["MSG-C16"], shows: ["エラーの窓", "欄の下"] },
  MASTER_NOT_FOUND: { messages: ["MSG-C22"], shows: ["エラーの窓", "欄の下"] },
  FORBIDDEN: { messages: ["MSG-C05"], shows: ["エラーの窓", "エラー案内の画面"] },
  UNAUTHENTICATED: { messages: ["MSG-C06"], shows: ["ログインの画面", "注意の窓"] },
  PASSWORD_CHANGE_REQUIRED: { messages: ["MSG-C19"], shows: ["パスワード変更の画面", "注意の窓"] },
  OPERATION_LOG_FAILED: { messages: ["MSG-C07"], shows: ["エラーの窓"] },
  RESULT_LIMIT_OVER: { messages: ["MSG-C08"], shows: ["一覧の場所", "注意の窓"] },
  NOT_FOUND: { messages: [], shows: ["エラーの窓", "エラー案内の画面"] },
  REPORT_OUTPUT_FAILED: { messages: ["MSG-C15"], shows: ["エラーの窓"] },
  INTERNAL_ERROR: { messages: ["MSG-C17"], shows: ["エラーの窓", "エラー案内の画面"] },
};

const UNEXPECTED = "MSG-C17";
const NOT_FOUND = "SC-33 MSG-01";
/** 当たる欄の下にも文を出すエラー */
const ON_FIELD = ["DUPLICATE_KEY", "MASTER_NOT_FOUND"];
/** 対象の名前が無いと文が作れないエラー */
const NEEDS_TARGET = [...ON_FIELD, "REPORT_OUTPUT_FAILED"];
const CAUTIONS = ["DUPLICATE_REQUEST", "RESULT_LIMIT_OVER"];

export function of({ code, on, target = null, own = {} }: ErrorCase): ErrorShown {
  const shown = (
    show: Place,
    message: string,
    kind: NoticeKind = "エラー",
    field: string | null = null,
  ): ErrorShown => ({
    show,
    kind,
    message,
    target,
    field,
  });
  if (code === "UNAUTHENTICATED") return shown("login", "MSG-C06", "注意");
  if (code === "PASSWORD_CHANGE_REQUIRED") return shown("password", "MSG-C19", "注意");
  if (code === "RESULT_LIMIT_OVER" && on !== "action") return shown("list", "MSG-C08", "注意");
  const mine = code === null ? undefined : own[code];
  if (mine) return shown("window", mine.id, mine.kind, target);
  if (code === "NOT_FOUND") return shown("guide", NOT_FOUND);
  if (on === "open") return shown("guide", code === "FORBIDDEN" ? "MSG-C05" : UNEXPECTED);
  const known = code !== null && Object.hasOwn(SERVER_ERRORS, code) ? SERVER_ERRORS[code] : undefined;
  if (!known || code === null || (NEEDS_TARGET.includes(code) && !target)) return shown("window", UNEXPECTED);
  const field = ON_FIELD.includes(code) ? target : null;
  return shown(
    on === "input" && field ? "field" : "window",
    known.messages[0],
    CAUTIONS.includes(code) ? "注意" : "エラー",
    field,
  );
}
