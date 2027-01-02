// 入力の確認（純粋な関数）。欄の部品と、登録を押したときの画面の確認が同じ文を使う
import { formatDate, parseDecimal } from "./format";

/** 欄の名前に言葉を続ける。英数字で終わる名前（ログイン ID）の後は、ほかの文と同じに空ける */
export const following = (label: string, rest: string) =>
  /[A-Za-z0-9]$/.test(label) ? `${label} ${rest}` : `${label}${rest}`;

/** 空なら誤りの文。文字の欄は ""、複数の選択は []、チェックは false が空。1 つを選ぶ欄は choose を渡す */
export function requiredError(
  label: string,
  value: string | readonly string[] | boolean,
  choose = false,
): string | undefined {
  if (typeof value === "boolean") return value ? undefined : following(label, "にチェックを入れてください。");
  if (value.length > 0) return undefined;
  return following(label, choose || typeof value !== "string" ? "を選んでください。" : "を入れてください。");
}

/** 文字のまま大小を比べる（Number にすると大きな値や小数の桁が落ちる）。読めない値は比べない（0） */
function compareDecimal(a: string | number, b: string | number): number {
  const x = parseDecimal(a);
  const y = parseDecimal(b);
  if (!x || !y) return 0;
  if (x.sign !== y.sign) return x.sign === "-" ? -1 : 1;
  const order = (p: string, q: string) => (p < q ? -1 : p > q ? 1 : 0);
  const length = Math.max(x.fraction.length, y.fraction.length);
  const size =
    x.integer.length - y.integer.length ||
    order(x.integer, y.integer) ||
    order(x.fraction.padEnd(length, "0"), y.fraction.padEnd(length, "0"));
  return x.sign === "-" ? -size : size;
}

export interface NumberRule {
  min?: number | string;
  max?: number | string;
  /** 入れてよい小数の桁数（既定は整数） */
  decimals?: number;
}

/** 数の欄の形と範囲の誤り。空は誤りにしない（必須は requiredError） */
export function numberError(value: string, { min, max, decimals = 0 }: NumberRule = {}): string | undefined {
  if (value === "") return undefined;
  const match = /^-?\d+(?:\.(\d+))?$/.exec(value);
  if (!match) return "半角の数字で入れてください。";
  if ((match[1]?.length ?? 0) > decimals) {
    return decimals === 0 ? "整数で入れてください。" : `小数は${decimals}桁までで入れてください。`;
  }
  const low = min !== undefined && compareDecimal(value, min) < 0;
  const high = max !== undefined && compareDecimal(value, max) > 0;
  if (!low && !high) return undefined;
  const show = (n: number | string) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  if (min !== undefined && max !== undefined) return `${show(min)}〜${show(max)}の数で入れてください。`;
  return min !== undefined && low
    ? `${show(min)}以上の数で入れてください。`
    : `${show(max ?? "")}以下の数で入れてください。`;
}

/** 文字の形の確認を作る。合わなければ誤りの文を返す（空は誤りにしない。必須は requiredError） */
const shape = (pattern: RegExp, text: string) => (value: string) =>
  value === "" || pattern.test(value) ? undefined : text;

export const postalCodeError = shape(/^\d{3}-\d{4}$/, "郵便番号は 999-9999 の形で入れてください。");
export const phoneNumberError = shape(/^[0-9-]+$/, "半角の数字とハイフンで入れてください。");
export const emailError = shape(/^[^@\s]+@[^@\s]+\.[^@\s]+$/, "メールアドレスの形で入れてください。");
/** 全角カタカナ（長音・中点・空白を含む） */
export const fullKanaError = shape(/^[ァ-ヿ 　]+$/, "全角カタカナで入れてください。");
/** 半角か全角のカタカナ。振込の名義で使う括弧・点・ハイフンも通す */
export const kanaError = shape(/^[ァ-ヿｦ-ﾟ 　()（）.．－-]+$/, "半角カナか全角カナで入れてください。");

/** 日付（yyyy-mm-dd）が入れてよい範囲の外なら誤りの文。空は誤りにしない */
export function dateRangeError(value: string, min?: string, max?: string): string | undefined {
  if (value === "") return undefined;
  if (min && value < min) return `${formatDate(min)} 以降の日を入れてください。`;
  if (max && value > max) return `${formatDate(max)} 以前の日を入れてください。`;
  return undefined;
}
