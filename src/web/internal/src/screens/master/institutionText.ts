// 医療機関マスタの画面（SC-06）だけで使うメッセージの文言。共通の文言は共通メッセージの表から引く
import type { ScreenText } from "../../../../shared/app/failure";

/** MSG-04 */
export const DESTINATION_LIMIT_OVER: ScreenText = {
  kind: "エラー",
  text: "1 つの医療機関に置ける納品先は 40 までです。使わない納品先を停止にしてください",
};
/** MSG-05 */
export const CLOSING_GROUP_MISMATCH: ScreenText = {
  kind: "エラー",
  text: "請求先の締め日区分と違います。請求先を選び直して、締め日区分を写し直してください",
  field: "billing_code",
};
/** MSG-06 */
export const BILLING_TYPE_MISMATCH: ScreenText = {
  kind: "エラー",
  text: "医療機関ごとの請求先には、医療機関を 1 つだけ結び付けられます。ほかの請求先か、法人一括の請求先を選んでください",
  field: "billing_code",
};
