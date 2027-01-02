// SC-07 の区画の入力の値と、送る形・画面の確認
import { incomplete } from "../../../../shared/screen/DateEntry";
import type { Version } from "../../../../shared/screen/DraftVersion";
import { fullKanaError, numberError } from "../../../../shared/validation";
import { NO_END, PRICE_RULE, endError } from "./edits";

export interface StandardPriceRow {
  valid_from: string;
  valid_to?: string | null;
  standard_price: number;
  version?: number;
}

/** API-053 */
export interface ProductDetail {
  product_code: string;
  product_name: string;
  product_name_kana?: string | null;
  specification?: string | null;
  maker_name?: string | null;
  class_code: string;
  gtin?: string | null;
  sales_unit: string;
  base_unit: string;
  units_per_sales_unit: number;
  lot_managed: boolean;
  serial_managed: boolean;
  expiry_managed: boolean;
  tax_code: string;
  sales_status: "販売中" | "販売終了";
  discontinued_on?: string | null;
  version: number;
  standard_prices?: StandardPriceRow[];
}

export interface ProductForm {
  productCode: string;
  productName: string;
  productNameKana: string;
  specification: string;
  makerName: string;
  classCode: string;
  gtin: string;
  taxCode: string;
  salesStatus: "販売中" | "販売終了";
  discontinuedOn: string;
  salesUnit: string;
  baseUnit: string;
  unitsPerSalesUnit: string;
  lotManaged: boolean;
  serialManaged: boolean;
  expiryManaged: boolean;
}

export const EMPTY_PRODUCT: ProductForm = {
  productCode: "",
  productName: "",
  productNameKana: "",
  specification: "",
  makerName: "",
  classCode: "",
  gtin: "",
  taxCode: "",
  salesStatus: "販売中",
  discontinuedOn: "",
  salesUnit: "",
  baseUnit: "",
  unitsPerSalesUnit: "",
  lotManaged: false,
  serialManaged: false,
  expiryManaged: false,
};

export const PRODUCT_FIELDS = Object.keys(EMPTY_PRODUCT) as (keyof ProductForm)[];

export function productFormOf(d: ProductDetail): ProductForm {
  return {
    productCode: d.product_code,
    productName: d.product_name,
    productNameKana: d.product_name_kana ?? "",
    specification: d.specification ?? "",
    makerName: d.maker_name ?? "",
    classCode: d.class_code,
    gtin: d.gtin ?? "",
    taxCode: d.tax_code,
    salesStatus: d.sales_status,
    discontinuedOn: d.discontinued_on ?? "",
    salesUnit: d.sales_unit,
    baseUnit: d.base_unit,
    unitsPerSalesUnit: String(d.units_per_sales_unit),
    lotManaged: d.lot_managed,
    serialManaged: d.serial_managed,
    expiryManaged: d.expiry_managed,
  };
}

export const gtinError = (value: string): string | undefined =>
  /^\d{0,14}$/.test(value) ? undefined : "半角の数字 14 桁までで入れてください。";

/** 入力の値と、API での欄の名前 */
export const PRODUCT_API_NAMES: Readonly<Record<keyof ProductForm, string>> = {
  productCode: "product_code",
  productName: "product_name",
  productNameKana: "product_name_kana",
  specification: "specification",
  makerName: "maker_name",
  classCode: "class_code",
  gtin: "gtin",
  taxCode: "tax_code",
  salesStatus: "sales_status",
  discontinuedOn: "discontinued_on",
  salesUnit: "sales_unit",
  baseUnit: "base_unit",
  unitsPerSalesUnit: "units_per_sales_unit",
  lotManaged: "lot_managed",
  serialManaged: "serial_managed",
  expiryManaged: "expiry_managed",
};

const REQUIRED = [
  "productCode",
  "productName",
  "classCode",
  "taxCode",
  "salesUnit",
  "baseUnit",
  "unitsPerSalesUnit",
] as const;

/** 画面の確認で誤りのある欄（必須の空と形）。重なりや GS1 バーコード番号の必須は API が確かめる */
export function productWrong(form: ProductForm): string[] {
  const wrong: (keyof ProductForm)[] = REQUIRED.filter((name) => form[name] === "");
  if (form.salesStatus === "販売終了" && (form.discontinuedOn === "" || incomplete(form.discontinuedOn)))
    wrong.push("discontinuedOn");
  if (fullKanaError(form.productNameKana)) wrong.push("productNameKana");
  if (gtinError(form.gtin)) wrong.push("gtin");
  if (form.unitsPerSalesUnit !== "" && numberError(form.unitsPerSalesUnit, { min: 1 })) wrong.push("unitsPerSalesUnit");
  return wrong.map((name) => PRODUCT_API_NAMES[name]);
}

function commonBody(form: ProductForm) {
  return {
    product_name: form.productName,
    product_name_kana: form.productNameKana || undefined,
    specification: form.specification || undefined,
    maker_name: form.makerName || undefined,
    class_code: form.classCode,
    gtin: form.gtin || undefined,
    tax_code: form.taxCode,
    sales_status: form.salesStatus,
    discontinued_on: form.salesStatus === "販売終了" ? form.discontinuedOn : undefined,
    sales_unit: form.salesUnit,
    base_unit: form.baseUnit,
    units_per_sales_unit: Number(form.unitsPerSalesUnit),
    lot_managed: form.lotManaged,
    serial_managed: form.serialManaged,
    expiry_managed: form.expiryManaged,
  };
}

export const productCreateBody = (form: ProductForm) => ({ product_code: form.productCode, ...commonBody(form) });
export const productUpdateBody = (form: ProductForm, version: Version) => ({ version, ...commonBody(form) });

export interface PriceForm {
  validFrom: string;
  validTo: string;
  price: string;
}

export const EMPTY_PRICE: PriceForm = { validFrom: "", validTo: "", price: "" };

export const PRICE_API_NAMES: Readonly<Record<keyof PriceForm, string>> = {
  validFrom: "valid_from",
  validTo: "valid_to",
  price: "standard_price",
};

export function priceWrong(form: PriceForm): string[] {
  const wrong: string[] = [];
  if (form.validFrom === "" || incomplete(form.validFrom)) wrong.push("valid_from");
  if (incomplete(form.validTo) || endError(form.validFrom, form.validTo)) wrong.push("valid_to");
  if (form.price === "" || numberError(form.price, PRICE_RULE)) wrong.push("standard_price");
  return wrong;
}

export const priceBody = (form: PriceForm) => ({
  valid_from: form.validFrom,
  valid_to: form.validTo || NO_END,
  standard_price: Number(form.price),
});
