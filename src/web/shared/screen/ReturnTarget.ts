// PA-23 窓を閉じた後の戻り先（MD-31）。名前で返し、欄やボタンを探すのは部品の側。表の正は画面一覧の「業務のエラーの戻り先」
export interface WrongField {
  field: string;
  /** 欄の入っているタブか「ほかの条件」 */
  in?: string;
}

export interface ReturnCase {
  kind: "完了" | "エラー" | "注意" | "確認";
  code?: string | null;
  screen: string;
  /** 窓を開く前の欄かボタン */
  before?: string;
  /** 前の欄かボタンが、無くなったか押せなくなった */
  beforeGone?: boolean;
  errors?: readonly (string | WrongField)[];
  /** タブの並び */
  order?: readonly string[];
  /** いま開いているタブとほかの条件 */
  opened?: readonly string[];
  /** 移った先の画面の番号 */
  movedTo?: string;
  /** エラーの当たる欄 */
  codeField?: string;
  entryFirst?: string | null;
  selectedRow?: string | null;
  userType?: string;
  /** 画面に当たるメッセージがある */
  own?: boolean;
}

export interface Returned {
  to: string | null;
  /** 先に開くタブか「ほかの条件」 */
  open: string | null;
}

export const RELOAD = "「読み直す」のボタン";

export const SCREEN_RETURNS: Readonly<Record<string, Readonly<Record<string, string>>>> = {
  "SC-01": {
    INSTITUTION_SUSPENDED: "医療機関",
    LICENSE_INVALID: "当たる明細の商品",
    ORDER_NOT_CHANGEABLE: "元のボタン（納品先か希望納品日を変えたときは納品先）",
    REQUEST_NOT_CORRECTABLE: "元のボタン",
  },
  "SC-02": {
    LICENSE_INVALID: "当たる明細の商品",
    INSTITUTION_SUSPENDED: "元のボタン",
    ORDER_NOT_CHANGEABLE: "元のボタン",
    WEB_ORDER_NOT_ALLOWED: "元のボタン",
  },
  "SC-04": {
    NOT_IN_CONSIGNMENT: "当たる行のロット番号",
    CONSIGNMENT_SHORTAGE: "当たる行の数量",
  },
  "SC-05": {
    LOT_ALREADY_STOPPED: "元のボタン",
  },
  "SC-06": {
    CLOSING_GROUP_MISMATCH: "請求先",
    BILLING_TYPE_MISMATCH: "請求先",
    DESTINATION_LIMIT_OVER: "元のボタン",
  },
  "SC-07": {
    GTIN_REQUIRED: "GS1 バーコード番号",
    PRICE_PERIOD_OVERLAP: "適用開始日",
  },
  "SC-08": {
    DUPLICATE_KEY: "適用開始日",
    PRICE_PERIOD_OVERLAP: "差し戻し理由",
    PRICE_NOT_EDITABLE: "元のボタン",
    NOT_PENDING_APPROVAL: "「読み直す」のボタン",
  },
  "SC-09": {
    HOLD_NOT_APPROVABLE: "元のボタン",
    NOT_ON_HOLD: "「読み直す」のボタン",
  },
  "SC-11": {
    LOGIN_FAILED: "パスワード（空にする）",
    ACCOUNT_SUSPENDED: "ログイン ID",
    ACCOUNT_LOCKED: "ログイン ID",
  },
  "SC-12": {
    FILE_FORMAT_ERROR: "ファイルの選択",
    FILE_ALREADY_IMPORTED: "ファイルの選択",
    ALLOCATION_OVER_RECEIPT: "当たる行の消込額",
    ALLOCATION_OVER_INVOICE: "当たる行の消込額",
    INVOICE_NOT_ISSUED: "「請求書を探す」",
    ALLOCATION_ALREADY_CANCELLED: "「読み直す」のボタン",
  },
  "SC-13": {
    INVOICE_NOT_ISSUED: "元のボタン",
  },
  "SC-17": {
    ORDER_NOT_CHANGEABLE: "「読み直す」のボタン",
    ORDER_LINE_NOT_TERMINABLE: "「読み直す」のボタン",
  },
  "SC-18": {
    ORDER_NOT_CHANGEABLE: "元のボタン",
  },
  "SC-20": {
    INVOICE_NOT_CANCELLABLE: "「読み直す」のボタン",
    INVOICE_HAS_ALLOCATION: "元のボタン",
    CLOSING_NOT_FINISHED: "元のボタン",
    INVOICE_NOT_ISSUED: "元のボタン",
    INVOICE_NOT_CANCELLED: "元のボタン",
  },
  "SC-22": {
    ROLE_NOT_ALLOWED: "役割の選択",
    MAIL_NOT_REGISTERED: "メールアドレス",
    VALIDATION_ERROR: "在籍状態か担当状態",
  },
  "SC-24": {
    REQUEST_NOT_CORRECTABLE: "「読み直す」のボタン",
  },
  "SC-25": {
    RETURN_QTY_OVER: "当たる行の返品数量",
  },
  "SC-26": {
    NOT_IN_CONSIGNMENT: "当たる行のロット番号",
    CONSIGNMENT_SHORTAGE: "当たる行の数量",
  },
  "SC-27": {
    NOT_IN_CONSIGNMENT: "当たる行の数えた数",
    CONSIGNMENT_SHORTAGE: "当たる行の数えた数",
  },
  "SC-28": {
    REPORT_NOT_CHANGEABLE: "「読み直す」のボタン",
    NOT_IN_CONSIGNMENT: "「読み直す」のボタン",
    CONSIGNMENT_SHORTAGE: "「読み直す」のボタン",
    "MSG-07": "元のボタン",
  },
  "SC-29": {
    BILLING_TYPE_MISMATCH: "請求区分",
  },
  "SC-30": {
    NOT_SEND_ERROR: "「読み直す」のボタン",
  },
  "SC-31": {
    RESET_TOKEN_INVALID: "申込のログイン ID",
    PASSWORD_POLICY_VIOLATION: "新しいパスワード",
  },
  "SC-32": {
    CURRENT_PASSWORD_MISMATCH: "今のパスワード",
    PASSWORD_POLICY_VIOLATION: "新しいパスワード",
    ACCOUNT_LOCKED: "ログインの画面へ移ってログイン ID",
  },
};

const LOGIN_ID = "ログイン ID";
const CURRENT_PASSWORD = "今のパスワード";
const FIRST_BUTTON = "メニューの最初のボタン";
const MOVED: Readonly<Record<string, string>> = {
  "SC-11": LOGIN_ID,
  "SC-14": FIRST_BUTTON,
  "SC-15": FIRST_BUTTON,
  "SC-32": CURRENT_PASSWORD,
};

function origin(c: ReturnCase): string | null {
  return (c.beforeGone ? (c.entryFirst ?? c.selectedRow) : c.before) ?? null;
}

/** 画面の並び（タブの順、タブの中の欄の順）で最初の誤りの欄 */
function firstWrong({ errors = [], order = [], opened = [] }: ReturnCase): Returned | null {
  const places = errors.map((e) => (typeof e === "string" ? { field: e, in: undefined } : e));
  const rank = (place: WrongField) => (place.in === undefined ? -1 : order.indexOf(place.in));
  const first = [...places].sort((a, b) => rank(a) - rank(b))[0];
  if (!first) return null;
  return { to: first.field, open: first.in !== undefined && !opened.includes(first.in) ? first.in : null };
}

/** 表の言い方を、戻り先の名前にする */
function named(text: string, c: ReturnCase): string | null {
  if (text.startsWith("元のボタン")) return origin(c);
  if (text.startsWith("当たる")) return c.codeField ?? origin(c);
  if (text === "在籍状態か担当状態") return c.userType === "社員" ? "在籍状態" : "担当状態";
  if (text.endsWith(LOGIN_ID)) return LOGIN_ID;
  return text.replace(/（.*）$/, "");
}

export function of(c: ReturnCase): Returned {
  const at = (to: string | null): Returned => ({ to, open: null });
  if (c.movedTo !== undefined) return at(MOVED[c.movedTo] ?? null);
  if (c.code === "UNAUTHENTICATED") return at(LOGIN_ID);
  if (c.code === "PASSWORD_CHANGE_REQUIRED") return at(CURRENT_PASSWORD);
  if (c.kind !== "エラー") return at(origin(c));
  const wrong = firstWrong(c);
  if (wrong) return wrong;
  const row = c.code ? SCREEN_RETURNS[c.screen]?.[c.code] : undefined;
  if (row) return at(named(row, c));
  switch (c.code) {
    case "VERSION_CONFLICT":
    case "IDEMPOTENCY_KEY_MISMATCH":
      return at(RELOAD);
    case "DUPLICATE_KEY":
    case "MASTER_NOT_FOUND":
      return at(c.codeField ?? origin(c));
    case "NOT_FOUND":
      return at(c.own ? "一覧" : origin(c));
    default:
      return at(origin(c));
  }
}
