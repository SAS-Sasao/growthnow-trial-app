// 金額と単価の欄に入れた文字（MD-31。PA-15・DC-254・DC-263）。全角と 3 桁ごとのカンマを受け、数字だけの値にする。
// decimals は入れてよい小数の桁数（既定は整数）

const half = (text: string) => text.normalize("NFKC").trim();

/** 数字だけの値。カンマが 3 桁ごとでない物や、読めない文字のある物は、入れたまま返す（欄の誤りになる）。小数の桁が多い値は丸めない */
export function plain(text: string, decimals = 0): string {
  const value = half(text);
  const readable = decimals > 0 ? /^(\d+|\d{1,3}(,\d{3})+)(\.\d+)?$/ : /^(\d+|\d{1,3}(,\d{3})+)$/;
  return value === "" || readable.test(value) ? value.replaceAll(",", "") : text;
}

/** 3 桁ごとのカンマか小数点を打っている途中か（この間は誤りを出さない） */
export function partial(text: string, decimals = 0): boolean {
  const value = half(text);
  return /^\d{1,3}(,\d{3})*,\d{0,2}$/.test(value) || (decimals > 0 && /^(\d+|\d{1,3}(,\d{3})+)\.$/.test(value));
}

/** 欄を離れている間に見せる形。3 桁ごとのカンマを付け、小数を decimals 桁にそろえる。読めない値と小数の桁が多い値は、そのまま返す */
export function shown(value: string, decimals = 0): string {
  const [, integer, fraction = ""] = /^(\d+)(?:\.(\d+))?$/.exec(value) ?? [];
  if (integer === undefined || fraction.length > decimals) return value;
  const grouped = integer.replace(/^0+(?=\d)/, "").replace(/\B(?=(\d{3})+$)/g, ",");
  return decimals > 0 ? `${grouped}.${fraction.padEnd(decimals, "0")}` : grouped;
}
