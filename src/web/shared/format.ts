// 項目の型ごとの表し方（ui-parts.yaml の formats）。文字列の小数は Number にしない（桁を落とさない）
export type FormatValue = string | number | null | undefined;

export const EMPTY = "－";

export interface Decimal {
  sign: "" | "-";
  integer: string;
  fraction: string;
}

/** 小数の読み取りはここだけ。整数部の前の 0 は落とし、読めない値は null */
export function parseDecimal(value: string | number): Decimal | null {
  const text = typeof value === "number" ? numberText(value) : value.trim();
  const match = /^([+-])?(\d+)(?:\.(\d+))?$/.exec(text);
  if (!match) return null;
  const integer = match[2].replace(/^0+(?=\d)/, "");
  const fraction = match[3] ?? "";
  const zero = /^0*$/.test(integer + fraction);
  return { sign: match[1] === "-" && !zero ? "-" : "", integer, fraction };
}

function numberText(value: number): string {
  if (!Number.isFinite(value)) return "";
  const text = String(value);
  // 指数の表し方になる極端な値だけ書き直す
  return text.includes("e") ? value.toFixed(Math.abs(value) < 1 ? 12 : 0) : text;
}

function group(integer: string): string {
  return integer.replace(/\B(?=(\d{3})+$)/g, ",");
}

function isEmpty(value: unknown): value is null | undefined | "" {
  return value === null || value === undefined || value === "";
}

/** 金額と単価。decimals を省くと、小数を持つ値は 2 桁、整数は小数なし。出す桁より下は切り捨てる */
export function formatMoney(value: FormatValue, options: { decimals?: 0 | 2 } = {}): string {
  if (isEmpty(value)) return EMPTY;
  const parsed = parseDecimal(value);
  if (!parsed) return String(value);
  const places = options.decimals ?? (/[1-9]/.test(parsed.fraction) ? 2 : 0);
  const fraction = places > 0 ? `.${parsed.fraction.padEnd(places, "0").slice(0, places)}` : "";
  const sign = /[1-9]/.test(parsed.integer + fraction) ? parsed.sign : "";
  return `${sign}${group(parsed.integer)}${fraction}円`;
}

export function formatQuantity(value: FormatValue, unit = ""): string {
  if (isEmpty(value)) return EMPTY;
  const parsed = parseDecimal(value);
  if (!parsed) return String(value);
  const fraction = parsed.fraction.replace(/0+$/, "");
  return `${parsed.sign}${group(parsed.integer)}${fraction ? `.${fraction}` : ""}${unit}`;
}

export function formatDate(value: FormatValue): string {
  if (isEmpty(value)) return EMPTY;
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(value));
  return match ? `${match[1]}/${Number(match[2])}/${Number(match[3])}` : String(value);
}

const JST_OFFSET_MS = 9 * 60 * 60 * 1000;

/** 日本時間の今日（yyyy-mm-dd） */
export function todayJst(): string {
  return new Date(Date.now() + JST_OFFSET_MS).toISOString().slice(0, 10);
}

/** 日本時間の今の日時（yyyy-mm-ddThh:mm） */
export function nowJst(): string {
  return new Date(Date.now() + JST_OFFSET_MS).toISOString().slice(0, 16);
}

/** 日本時間のその日の最初の時刻（API の「から」） */
export const dayStartJst = (day: string): string => `${day}T00:00:00+09:00`;

/** 日本時間のその日の最後の時刻。API の「まで」は以下の比べなので、DB の時刻の細かさ（マイクロ秒）まで入れる */
export const dayEndJst = (day: string): string => `${day}T23:59:59.999999+09:00`;

/** 分まで入れた日時（yyyy-mm-ddThh:mm）の始まり（API の「から」） */
export const minuteStartJst = (minute: string): string => `${minute}:00+09:00`;

/** 分まで入れた日時の終わり（API の「まで」）。その分の中の記録を落とさない */
export const minuteEndJst = (minute: string): string => `${minute}:59.999999+09:00`;

/** years 年前の同じ月日。その年に無い日（2 月 29 日）は 2 月 28 日 */
export function yearsBefore(day: string, years: number): string {
  const [year, month, date] = day.split("-");
  const before = Number(year) - years;
  const leap = before % 4 === 0 && (before % 100 !== 0 || before % 400 === 0);
  return `${before}-${month}-${month === "02" && date === "29" && !leap ? "28" : date}`;
}

/** 日本時間の yyyy/m/d HH:mm。時差の書かれていない値は UTC として読む */
export function formatDateTime(value: FormatValue): string {
  if (isEmpty(value)) return EMPTY;
  const text = String(value);
  const zoned = /(Z|[+-]\d{2}:?\d{2})$/i.test(text) ? text : `${text}Z`;
  const time = Date.parse(zoned);
  if (Number.isNaN(time)) return text;
  const jst = new Date(time + JST_OFFSET_MS);
  const two = (n: number) => String(n).padStart(2, "0");
  return (
    `${jst.getUTCFullYear()}/${jst.getUTCMonth() + 1}/${jst.getUTCDate()} ` +
    `${two(jst.getUTCHours())}:${two(jst.getUTCMinutes())}`
  );
}

/** 番号とコード。0 で埋めた桁を落とさず、そのまま出す */
export function formatCode(value: FormatValue): string {
  return isEmpty(value) ? EMPTY : String(value);
}

/** 当てはまるときだけ意味の言葉を出す */
export function formatFlag(value: boolean | null | undefined, word: string): string {
  if (value === null || value === undefined) return EMPTY;
  return value ? word : "";
}
