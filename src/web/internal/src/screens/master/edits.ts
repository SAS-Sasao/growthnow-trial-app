// 読み直した値へ入れかけを載せ直す（版の食い違いと操作の後の読み直しで、入れた値を消さない）
export function keepEdits<T extends object>(form: T, saved: T, loaded: T, sent: readonly (keyof T)[] = []): T {
  const edited = (Object.keys(loaded) as (keyof T)[]).filter((key) => !sent.includes(key) && form[key] !== saved[key]);
  return { ...loaded, ...Object.fromEntries(edited.map((key) => [key, form[key]])) };
}

export const changed = <T extends object>(form: T, saved: T): boolean => JSON.stringify(form) !== JSON.stringify(saved);

/** 終わりが無い期間の適用終了日（DC-182） */
export const NO_END = "9999-12-31";

/** 応答の適用終了日。無いか 9999-12-31 は終わりが無い（空） */
export const endDateOf = (value: string | null | undefined): string => (!value || value === NO_END ? "" : value);

export const endError = (validFrom: string, validTo: string): string | undefined =>
  validTo !== "" && validFrom !== "" && validTo < validFrom ? "適用開始日以後の日を入れてください。" : undefined;

/** 単価（decimal(12,2)・0.01 円以上。DC-153・DC-182） */
export const PRICE_RULE = { min: "0.01", max: "9999999999.99", decimals: 2 } as const;
