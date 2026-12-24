// PA-06 探して選ぶ小窓の条件と列（ui-parts.yaml の 5 種。画面ごとに変えない）
// 条件の key は API の問い合わせの名前、列の key は応答の項目の名前（specs/design/sales/openapi.yaml）
import type { StatusKind } from "../statuses";

export interface PickerCondition<C extends string> {
  key: C;
  label: string;
  kind: "text" | "select";
  hint?: string;
}

export interface PickerColumn<R extends string> {
  key: R;
  label: string;
  align?: "end";
  mono?: boolean;
  format?: "money";
  /** 区分の表（statuses.ts）にある状態の列は、状態の印で出す */
  statusKind?: StatusKind;
}

export interface PickerDefinition<C extends string, R extends string> {
  /** 探す物の名前（共通メッセージの {対象}） */
  subject: string;
  title: string;
  api: string;
  conditions: readonly PickerCondition<C>[];
  columns: readonly PickerColumn<R>[];
}

/** id は行を区別する値（画面に出さない） */
export type PickerRow<R extends string> = { readonly id: string } & Readonly<Record<R, string | number | null>>;

function define<C extends string, R extends string>(definition: PickerDefinition<C, R>): PickerDefinition<C, R> {
  return definition;
}

export const institutionPicker = define({
  subject: "医療機関",
  title: "医療機関を探す",
  api: "API-038",
  conditions: [
    { key: "institution_code", label: "医療機関コード", kind: "text", hint: "一致で探す。例: H0001" },
    { key: "keyword", label: "医療機関名かカナの一部", kind: "text" },
    { key: "institution_type", label: "医療機関種別", kind: "select" },
    { key: "office_code", label: "担当営業所", kind: "select" },
  ],
  columns: [
    { key: "institution_code", label: "医療機関コード", mono: true },
    { key: "institution_name", label: "医療機関名" },
    { key: "institution_type", label: "医療機関種別" },
    { key: "office_code", label: "担当営業所" },
    { key: "trade_status", label: "取引状態" },
  ],
});

export const internalProductPicker = define({
  subject: "商品",
  title: "商品を探す",
  api: "API-052",
  conditions: [
    { key: "product_code", label: "商品コード", kind: "text", hint: "一致で探す" },
    { key: "keyword", label: "商品名かカナか規格の一部", kind: "text" },
    { key: "maker_name", label: "メーカー名の一部", kind: "text" },
    { key: "gtin", label: "GS1 バーコード番号", kind: "text", hint: "一致で探す" },
  ],
  columns: [
    { key: "product_code", label: "商品コード", mono: true },
    { key: "product_name", label: "商品名" },
    { key: "specification", label: "規格" },
    { key: "maker_name", label: "メーカー名" },
    { key: "sales_unit", label: "販売単位" },
    { key: "sales_status", label: "販売状態" },
  ],
});

export const portalProductPicker = define({
  subject: "商品",
  title: "商品を探す",
  api: "API-015",
  conditions: [
    { key: "keyword", label: "商品名か規格かメーカー名の一部", kind: "text" },
    { key: "gtin", label: "GS1 バーコード番号", kind: "text", hint: "一致で探す" },
  ],
  columns: [
    { key: "product_name", label: "商品名" },
    { key: "specification", label: "規格" },
    { key: "maker_name", label: "メーカー名" },
    { key: "sales_unit", label: "販売単位" },
    { key: "contract_price", label: "単価", align: "end", format: "money" },
  ],
});

export const billingPicker = define({
  subject: "請求先",
  title: "請求先を探す",
  api: "API-048",
  conditions: [
    { key: "billing_code", label: "請求先コード", kind: "text", hint: "一致で探す" },
    { key: "keyword", label: "請求先名か振込名義カナの一部", kind: "text" },
    { key: "billing_type", label: "請求区分", kind: "select" },
  ],
  columns: [
    { key: "billing_code", label: "請求先コード", mono: true },
    { key: "billing_name", label: "請求先名" },
    { key: "billing_type", label: "請求区分" },
    { key: "closing_day_type", label: "締め日区分" },
  ],
});

export const userPicker = define({
  subject: "利用者",
  title: "利用者を探す",
  api: "API-086",
  conditions: [
    { key: "keyword", label: "氏名かログイン ID の一部", kind: "text" },
    { key: "user_type", label: "利用者区分", kind: "select" },
    { key: "user_status", label: "利用状態", kind: "select" },
  ],
  columns: [
    { key: "display_name", label: "氏名" },
    { key: "login_id", label: "ログイン ID", mono: true },
    { key: "user_type", label: "利用者区分" },
    { key: "user_status", label: "利用状態" },
  ],
});
