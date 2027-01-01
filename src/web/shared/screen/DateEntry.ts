// 日付の欄の中身（MD-31。PA-03・PA-15）。ブラウザは、途中まで入れた日付の値を空にして返すので、空と分けて持つ

/** 途中まで入れた日付を表す値。欄では打てない文字で始め、利用者の入れた文字とぶつけない。日付と比べると、どの日よりも前になる */
const HALF = "\u0000(途中まで)";

export const HALF_TEXT = "日付を最後まで入れるか、空にしてください。";

/** 欄の値。half は、ブラウザが「日付として読めない」と知らせたか */
export const read = ({ value, half }: { value: string; half: boolean }): string => (half ? HALF : value);

/** 欄に渡す値。途中までの中身は欄そのものが持っている */
export const shown = (value: string): string => (incomplete(value) ? "" : value);

/** 途中までの日付か。入力の値や検索の条件の全体を渡すと、その中のどこかにあるか */
export function incomplete(value: unknown): boolean {
  if (typeof value === "string") return value === HALF;
  return typeof value === "object" && value !== null && Object.values(value).some(incomplete);
}
