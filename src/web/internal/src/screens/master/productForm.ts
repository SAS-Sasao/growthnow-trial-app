// SC-07 の区画の入力の値と、送る形・画面の確認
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

/** 画面の確認（必須の空と形）。重なりや GS1 バーコード番号の必須は API が確かめる */
export function productValid(form: ProductForm): boolean {
  const required = [
    form.productCode,
    form.productName,
    form.classCode,
    form.taxCode,
    form.salesUnit,
    form.baseUnit,
    form.unitsPerSalesUnit,
  ];
  if (form.salesStatus === "販売終了") required.push(form.discontinuedOn);
  return (
    !required.includes("") &&
    !fullKanaError(form.productNameKana) &&
    !gtinError(form.gtin) &&
    !numberError(form.unitsPerSalesUnit, { min: 1 })
  );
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
export const productUpdateBody = (form: ProductForm, version: number) => ({ version, ...commonBody(form) });

export interface PriceForm {
  validFrom: string;
  validTo: string;
  price: string;
}

export const EMPTY_PRICE: PriceForm = { validFrom: "", validTo: "", price: "" };

export const priceValid = (form: PriceForm): boolean =>
  form.validFrom !== "" && form.price !== "" && !numberError(form.price, PRICE_RULE) && !endError(form.validFrom, form.validTo);

export const priceBody = (form: PriceForm) => ({
  valid_from: form.validFrom,
  valid_to: form.validTo || NO_END,
  standard_price: Number(form.price),
});
