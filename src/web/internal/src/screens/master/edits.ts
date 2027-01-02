// 期間と単価の決まり（SC-07・08・21）
import { incomplete } from "../../../../shared/screen/DateEntry";

/** 終わりが無い期間の適用終了日（DC-182） */
export const NO_END = "9999-12-31";

/** 応答の適用終了日。無いか 9999-12-31 は終わりが無い（空） */
export const endDateOf = (value: string | null | undefined): string => (!value || value === NO_END ? "" : value);

/** 途中まで入れた日付の誤りは、日付の欄の部品が出す */
export const endError = (validFrom: string, validTo: string): string | undefined =>
  validTo !== "" && validFrom !== "" && !incomplete(validTo) && validTo < validFrom
    ? "適用開始日以後の日を入れてください。"
    : undefined;

/** 単価（decimal(12,2)・0.01 円以上。DC-153・DC-182） */
export const PRICE_RULE = { min: "0.01", max: "9999999999.99", decimals: 2 } as const;
