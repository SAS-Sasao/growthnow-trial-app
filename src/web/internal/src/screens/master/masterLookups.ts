// コードの欄で引く口（請求先 API-048・商品 API-052）。医療機関は ../institutions
import { billingPicker, choicesOf, internalProductPicker, type CodeMatch, type CodePicker } from "../../../../shared";
import { request, type Query } from "../../../../shared/app/api";
import type { Page } from "../../../../shared/app/types";
import { BILLING_TYPES, type BillingListRow, type ProductRow } from "./masterTypes";

const searchBilling = (query: Query) => request<Page<BillingListRow>>("/api/internal/billing-parties", { query });
const searchProducts = (query: Query) => request<Page<ProductRow>>("/api/internal/products", { query });

/** コードの一致で引き、無ければ名前の一部で引く。コードの桁を超える入力は名前だけで引く */
async function lookup<Row>(
  input: string,
  codeKey: string,
  codeLength: number,
  search: (query: Query) => Promise<Page<Row>>,
  toMatch: (row: Row) => CodeMatch,
): Promise<CodeMatch | readonly CodeMatch[] | null> {
  if (input.length <= codeLength) {
    const exact = await search({ [codeKey]: input });
    if (exact.items.length > 0) return toMatch(exact.items[0]);
  }
  const found = await search({ keyword: input, size: 20 });
  return found.items.length > 0 ? found.items.map(toMatch) : null;
}

/** onRow は引けた行を知らせる（請求区分と締め日区分を写すため）。withType は名前の後に請求区分を添える */
export const lookupBilling =
  (onRow?: (row: BillingListRow) => void, withType = false) =>
  (input: string) =>
    lookup(input, "billing_code", 10, searchBilling, (row) => {
      onRow?.(row);
      return {
        code: row.billing_code,
        name: withType ? `${row.billing_name}（${row.billing_type}）` : row.billing_name,
      };
    });

export const billingCodePicker: CodePicker<
  "billing_code" | "keyword" | "billing_type",
  "billing_code" | "billing_name" | "billing_type" | "closing_day_type"
> = {
  definition: billingPicker,
  codeOf: (row) => String(row.billing_code),
  options: { billing_type: choicesOf(BILLING_TYPES) },
  search: async (conditions, page) => {
    const found = await searchBilling({ ...conditions, page, size: 50 });
    return {
      total: found.total,
      rows: found.items.map((row) => ({
        id: row.billing_code,
        billing_code: row.billing_code,
        billing_name: row.billing_name,
        billing_type: row.billing_type,
        closing_day_type: row.closing_day_type ?? null,
      })),
    };
  },
};

export interface ProductMatch extends CodeMatch {
  standardPrice?: ProductRow["standard_price"];
}

export const lookupProduct = (input: string) =>
  lookup(
    input,
    "product_code",
    20,
    searchProducts,
    (row): ProductMatch => ({ code: row.product_code, name: row.product_name, standardPrice: row.standard_price }),
  );

type ProductPicker = typeof internalProductPicker;

export const productCodePicker: CodePicker<
  ProductPicker["conditions"][number]["key"],
  ProductPicker["columns"][number]["key"]
> = {
  definition: internalProductPicker,
  codeOf: (row) => String(row.product_code),
  search: async (conditions, page) => {
    const found = await searchProducts({ ...conditions, page, size: 50 });
    return {
      total: found.total,
      rows: found.items.map((row) => ({
        id: row.product_code,
        product_code: row.product_code,
        product_name: row.product_name,
        specification: row.specification ?? null,
        maker_name: row.maker_name ?? null,
        sales_unit: row.sales_unit ?? null,
        sales_status: row.sales_status ?? null,
      })),
    };
  },
};
