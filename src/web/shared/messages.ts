// 共通メッセージの表。文言は messages.json（ui-parts.yaml の messages の写し）だけに置き、画面に書き写さない
import table from "./messages.json";

export type MessageKind = "エラー" | "注意" | "情報" | "確認" | "完了";

export interface CommonMessage {
  id: string;
  kind: MessageKind;
  text: string;
}

/** 部品の Message と並べないところで使う呼び名（index.ts は CommonMessage だけを出す） */
export type Message = CommonMessage;

export type MessageValues= Readonly<Record<string, string | number>>;

interface Entry extends CommonMessage {
  code?: string;
}

const entries = table as readonly Entry[];

/** 想定外の失敗。表に無いエラーのコードもこれで伝える */
const UNEXPECTED_ID = "MSG-C17";

// 差し込みが足りないときは足りない名前を返す（例外にするか、別の文言に落とすかは呼ぶ側が決める）
function fill(entry: Entry, values: MessageValues): CommonMessage | string {
  let missing = "";
  const text = entry.text.replace(/\{([^{}]+)\}([ぁ-んァ-ヶ一-龠])?/g, (_, name: string, next = "") => {
    const value = values[name];
    if (value === undefined || value === "") {
      missing = name;
      return "";
    }
    const shown = typeof value === "number" ? value.toLocaleString("ja-JP") : value;
    // 英字で終わる値（操作記録の CSV）と、続く日本語の間は 1 字空ける
    return next && /[A-Za-z]$/.test(shown) ? `${shown} ${next}` : `${shown}${next}`;
  });
  return missing || { id: entry.id, kind: entry.kind, text };
}

// ID は JSON の読み込みで string に広がるので、型では絞らない。表に無い ID と足りない差し込みは例外
export function message(id: string, values: MessageValues = {}): CommonMessage {
  const entry = entries.find((e) => e.id === id);
  if (!entry) throw new Error(`共通メッセージに ${id} が無い`);
  const filled = fill(entry, values);
  if (typeof filled === "string") throw new Error(`${id} の差し込み「${filled}」が無い`);
  return filled;
}

// 失敗を画面に出す途中では例外にしない。差し込みが足りなければ fallbackId の文言にする
function fromCode(code: unknown, values: MessageValues, fallbackId: string): CommonMessage {
  const entry = typeof code === "string" ? entries.find((e) => e.code === code) : undefined;
  if (!entry) return message(fallbackId);
  const filled = fill(entry, values);
  if (typeof filled !== "string") return filled;
  if (import.meta.env.DEV) console.warn(`${entry.id} の差し込み「${filled}」が無い`);
  return message(fallbackId);
}

export function messageForCode(code: string, values: MessageValues = {}): CommonMessage {
  return fromCode(code, values, UNEXPECTED_ID);
}

/** catch した値の code から共通メッセージを引く。code が無い・表に無いときは fallbackId */
export function messageFromError(
  error: unknown,
  values: MessageValues = {},
  fallbackId: string = UNEXPECTED_ID,
): CommonMessage {
  const code = typeof error === "object" && error !== null && "code" in error ? error.code : undefined;
  return fromCode(code, values, fallbackId);
}
