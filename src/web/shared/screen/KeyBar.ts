// キーの帯（PA-01）の計算。押したキーから動かす操作を決め、帯に並べる物を返す。描かない。
// 割り当ては仮（INQ-207）

/** 携帯の幅（これ以下ではファンクションキーを受けない）。tokens.css の 720px と同じ */
export const NARROW_WIDTH = 720;

export type KeyOp = "back" | "help" | "new" | "search" | "clear" | "primary";
export type ResolvedOp = KeyOp | "closeWindow" | "closePicker" | "closeView" | "showList" | "submit";

export interface KeyPress {
  key: string;
  ctrl?: boolean;
  /** Alt・Shift・Meta のどれかを一緒に押している */
  modified?: boolean;
  /** 押したままで続けて届いた */
  repeat?: boolean;
  /** 日本語の変換の途中 */
  composing?: boolean;
}

/** 開いている物。entry（登録の欄）は Esc で閉じない */
export type Opened = "window" | "picker" | "view" | "alternate" | "entry";

export interface ScreenState {
  side: "internal" | "portal";
  width: number;
  /** 画面の番号。主な操作を下の表から引く */
  screen?: string;
  /** 使える操作と、その名前。無い操作のキーは使えない */
  ops: { back?: string; help?: string; new?: string; search?: string; clear?: string };
  /** 主な操作の名前。画面がじかに渡すときは表を引かない（null は主な操作なし） */
  primary?: string | null;
  /** 選んだ行。新しく入れているときは null */
  selected?: string | null;
  /** 開いているタブ */
  tab?: string;
  roles?: readonly string[];
  open?: readonly Opened[];
  busy?: boolean;
  /** ログインの前の画面は false */
  signedIn?: boolean;
  /** ログインの前の画面で、欄のある区画のボタンの名前 */
  form?: string;
}

export interface Resolved {
  op: ResolvedOp | null;
  /** 動かす操作の名前 */
  label: string | null;
  /** ブラウザの動きを止める */
  prevent: boolean;
}

export interface KeyItem {
  key: string;
  op: KeyOp;
  label: string;
  enabled: boolean;
}

/** 主な操作が「探す」の画面。F3 で探し、F9 は使わない */
const SEARCH = "探す";

type PrimaryRule = (state: Pick<ScreenState, "selected" | "tab" | "roles">) => string | null;

function contractPrice({ selected, roles = [] }: Parameters<PrimaryRule>[0]): string | null {
  const enters = roles.includes("SALES_ADMIN");
  if (!selected) return enters ? "契約単価を登録" : null;
  if (selected === "承認") return null;
  // 兼ねる人には、影響の小さい方を当てる（承認はボタンだけ）
  if (enters) return "契約単価を変更";
  return roles.includes("BRANCH_MANAGER") && selected === "入力" ? "承認して当てる" : null;
}

/** 画面ごとの主な操作。ここに無い画面は primary を渡す */
const PRIMARY: Readonly<Record<string, PrimaryRule>> = {
  "SC-02": ({ selected }) => (selected ? "注文を変更" : "注文を出す"),
  "SC-07": ({ selected, tab }) => (tab === "標準単価の履歴" ? "標準単価を足す" : selected ? "商品を変更" : "商品を登録"),
  "SC-08": contractPrice,
  "SC-22": ({ selected }) => (selected ? "利用者を変更" : "利用者を登録"),
  "SC-23": () => SEARCH,
  "SC-32": () => "パスワードを変更",
};

/** その時の主な操作の名前。無ければ null */
export function primaryOf(state: Pick<ScreenState, "screen" | "primary" | "selected" | "tab" | "roles">): string | null {
  if (state.primary !== undefined) return state.primary;
  return (state.screen && PRIMARY[state.screen]?.(state)) || null;
}

/** 帯の並び。使えないキーも同じ位置に残す */
const KEYS: readonly { key: string; code: string; op: KeyOp; name: string }[] = [
  { key: "Esc", code: "Escape", op: "back", name: "戻る" },
  { key: "F1", code: "F1", op: "help", name: "ヘルプ" },
  { key: "F2", code: "F2", op: "new", name: "新規" },
  { key: "F3", code: "F3", op: "search", name: SEARCH },
  { key: "F4", code: "F4", op: "clear", name: "条件を消す" },
  { key: "F9", code: "F9", op: "primary", name: "登録" },
];

/** 操作の名前。今は使えないなら null */
function labelOf(op: KeyOp, state: ScreenState): string | null {
  if (op !== "primary") return state.ops[op] ?? null;
  const primary = primaryOf(state);
  return primary === SEARCH ? null : primary;
}

/** Esc は手前に開いている物から 1 つずつ閉じる */
const CLOSES: readonly [Opened, ResolvedOp][] = [
  ["window", "closeWindow"],
  ["picker", "closePicker"],
  ["view", "closeView"],
  ["alternate", "showList"],
];

const usesFunctionKeys = (state: ScreenState) => state.side === "internal" && state.width > NARROW_WIDTH;

export function resolve(press: KeyPress, state: ScreenState): Resolved {
  const leave: Resolved = { op: null, label: null, prevent: false };
  const nothing: Resolved = { op: null, label: null, prevent: true };
  const { key, ctrl = false } = press;
  if (press.composing || press.modified) return leave;

  const signedIn = state.signedIn !== false;
  if (key === "Enter" && !ctrl) {
    // 欄の Enter は form の送信に任せるので、ブラウザの動きは止めない
    return !signedIn && state.form ? { op: "submit", label: state.form, prevent: false } : leave;
  }
  const assigned = ctrl ? undefined : KEYS.find((k) => k.code === key);
  if (!assigned && !(ctrl && key === "Enter")) return leave;
  if (assigned && assigned.op !== "back" && !usesFunctionKeys(state)) return leave;
  if (press.repeat) return nothing;

  const open = state.open ?? [];
  if (key === "Escape") {
    const close = CLOSES.find(([what]) => open.includes(what));
    // 窓と小窓は自分で Esc を受けて閉じるので、ブラウザの動きを止めない
    if (close) return { op: close[1], label: null, prevent: close[0] === "view" || close[0] === "alternate" };
  } else if (open.includes("window") || open.includes("picker")) {
    return nothing;
  }
  if (state.busy) return nothing;
  if (!signedIn && assigned?.op !== "back") return nothing;

  const op: KeyOp = assigned?.op ?? (primaryOf(state) === SEARCH ? "search" : "primary");
  const label = labelOf(op, state);
  return label === null ? nothing : { op, label, prevent: true };
}

export function items(state: ScreenState): { keys: KeyItem[]; buttons: string[] } {
  if (!usesFunctionKeys(state)) {
    const primary = labelOf("primary", state);
    return { keys: [], buttons: primary ? [primary] : [] };
  }
  const keys = KEYS.map(({ key, op, name }) => {
    const label = labelOf(op, state);
    return { key, op, label: label ?? name, enabled: label !== null };
  });
  return { keys, buttons: [] };
}
