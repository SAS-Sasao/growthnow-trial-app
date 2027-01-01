// 金額の欄に入れた文字（MD-31。PA-15・DC-254）。全角と 3 桁ごとのカンマを受け、数字だけの値にする

const half = (text: string) => text.normalize("NFKC").trim();

/** 数字だけの値。カンマが 3 桁ごとでない物や、読めない文字のある物は、入れたまま返す（欄の誤りになる） */
export function plain(text: string): string {
  const value = half(text);
  return value === "" || /^(\d+|\d{1,3}(,\d{3})+)$/.test(value) ? value.replaceAll(",", "") : text;
}

/** 3 桁ごとのカンマを打っている途中か（この間は誤りを出さない） */
export const partial = (text: string): boolean => /^\d{1,3}(,\d{3})*,\d{0,2}$/.test(half(text));
