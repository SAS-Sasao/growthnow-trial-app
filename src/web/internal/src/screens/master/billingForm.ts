// SC-29 の請求先の項目。読んだ値との変換・送る本文・画面の確認
import { emailError, kanaError, phoneNumberError, postalCodeError } from "../../../../shared";
import type { Version } from "../../../../shared/screen/DraftVersion";
import type { BillingDetail } from "./masterTypes";

export interface BillingForm {
  code: string;
  name: string;
  type: string;
  attention: string;
  postalCode: string;
  address: string;
  phone: string;
  email: string;
  kana: string;
  closing: string;
}

export const EMPTY_BILLING: BillingForm = {
  code: "",
  name: "",
  type: "医療機関ごと",
  attention: "",
  postalCode: "",
  address: "",
  phone: "",
  email: "",
  kana: "",
  closing: "",
};

export const formOf = (d: BillingDetail): BillingForm => ({
  code: d.billing_code,
  name: d.billing_name,
  type: d.billing_type,
  attention: d.attention ?? "",
  postalCode: d.postal_code,
  address: d.address,
  phone: d.phone_no ?? "",
  email: d.invoice_email ?? "",
  kana: d.payer_name_kana ?? "",
  closing: d.closing_day_type ?? "",
});

function body(f: BillingForm) {
  return {
    billing_name: f.name,
    billing_type: f.type,
    attention: f.attention || undefined,
    postal_code: f.postalCode,
    address: f.address,
    phone_no: f.phone || undefined,
    invoice_email: f.email || undefined,
    payer_name_kana: f.kana || undefined,
    closing_day_type: f.type === "法人一括" ? f.closing : undefined,
  };
}

export const createBody = (f: BillingForm) => ({ billing_code: f.code, ...body(f) });
export const updateBody = (f: BillingForm, version: Version) => ({ version, ...body(f) });

export function hasProblem(f: BillingForm): boolean {
  const required = [f.code, f.name, f.type, f.postalCode, f.address];
  if (f.type === "法人一括") required.push(f.closing);
  return (
    required.includes("") ||
    [postalCodeError(f.postalCode), phoneNumberError(f.phone), emailError(f.email), kanaError(f.kana)].some(Boolean)
  );
}

/** API の項目の名前。直した欄の、API が返した誤りを消すために使う */
export const API_NAMES: Readonly<Record<keyof BillingForm, string>> = {
  code: "billing_code",
  name: "billing_name",
  type: "billing_type",
  attention: "attention",
  postalCode: "postal_code",
  address: "address",
  phone: "phone_no",
  email: "invoice_email",
  kana: "payer_name_kana",
  closing: "closing_day_type",
};
