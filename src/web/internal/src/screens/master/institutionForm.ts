// SC-06 の医療機関の項目。区画ごとの項目の並び・読んだ値との変換・送る本文・画面の確認
import { fullKanaError, phoneNumberError, postalCodeError } from "../../../../shared";
import type { InstitutionDetail } from "./masterTypes";

export interface InstitutionForm {
  code: string;
  name: string;
  kana: string;
  type: string;
  office: string;
  salesRep: string;
  postalCode: string;
  address: string;
  phone: string;
  consignment: boolean;
  tradeStatus: string;
  stoppedOn: string;
  webOrder: boolean;
  edi: boolean;
  ediCode: string;
  billing: string;
  closing: string;
  invoiceMail: boolean;
  lotOnInvoice: boolean;
}

export type FormKey = keyof InstitutionForm;

export const BASIC_KEYS: readonly FormKey[] = [
  "code", "name", "kana", "type", "office", "salesRep", "postalCode", "address", "phone", "consignment", "tradeStatus", "stoppedOn",
];
export const WEB_KEYS: readonly FormKey[] = ["webOrder", "edi", "ediCode"];
export const BILLING_KEYS: readonly FormKey[] = ["billing", "closing", "invoiceMail", "lotOnInvoice"];

export const EMPTY_INSTITUTION: InstitutionForm = {
  code: "",
  name: "",
  kana: "",
  type: "",
  office: "",
  salesRep: "",
  postalCode: "",
  address: "",
  phone: "",
  consignment: false,
  tradeStatus: "取引中",
  stoppedOn: "",
  webOrder: false,
  edi: false,
  ediCode: "",
  billing: "",
  closing: "月末",
  invoiceMail: false,
  lotOnInvoice: false,
};

export const formOf = (d: InstitutionDetail): InstitutionForm => ({
  code: d.institution_code,
  name: d.institution_name,
  kana: d.institution_name_kana ?? "",
  type: d.institution_type,
  office: d.office_code,
  salesRep: d.sales_rep_no ?? "",
  postalCode: d.postal_code ?? "",
  address: d.address ?? "",
  phone: d.phone_no ?? "",
  consignment: d.consignment_enabled,
  tradeStatus: d.trade_status,
  stoppedOn: d.trade_stopped_on ?? "",
  webOrder: d.web_order_enabled,
  edi: d.edi_enabled,
  ediCode: d.edi_partner_code ?? "",
  billing: d.billing_code,
  closing: d.closing_day_type,
  invoiceMail: d.invoice_mail_required,
  lotOnInvoice: d.lot_on_invoice,
});

/** 読んだ値の上に、keys の項目だけ入れた値を載せる（ほかの区画の入れかけは送らない） */
export function merged(saved: InstitutionForm, form: InstitutionForm, keys: readonly FormKey[]): InstitutionForm {
  return { ...saved, ...Object.fromEntries(keys.map((key) => [key, form[key]])) };
}

function body(f: InstitutionForm) {
  return {
    institution_name: f.name,
    institution_name_kana: f.kana,
    institution_type: f.type,
    billing_code: f.billing,
    office_code: f.office,
    sales_rep_no: f.salesRep || undefined,
    closing_day_type: f.closing,
    invoice_mail_required: f.invoiceMail,
    lot_on_invoice: f.lotOnInvoice,
    consignment_enabled: f.consignment,
    web_order_enabled: f.webOrder,
    edi_enabled: f.edi,
    edi_partner_code: f.ediCode || undefined,
    postal_code: f.postalCode || undefined,
    address: f.address || undefined,
    phone_no: f.phone || undefined,
    trade_status: f.tradeStatus,
    trade_stopped_on: f.tradeStatus === "取引停止" ? f.stoppedOn : undefined,
  };
}

export const createBody = (f: InstitutionForm) => ({ institution_code: f.code, ...body(f) });
export const updateBody = (f: InstitutionForm, version: number) => ({ version, ...body(f) });

/** keys の項目に欠けか形の誤りがあるか（API-040・041 の必須と画面の確認） */
export function hasProblem(f: InstitutionForm, keys: readonly FormKey[]): boolean {
  const required: FormKey[] = ["code", "name", "kana", "type", "office", "billing", "closing", "tradeStatus"];
  if (f.edi) required.push("ediCode");
  if (f.tradeStatus === "取引停止") required.push("stoppedOn");
  const missing = required.some((key) => keys.includes(key) && f[key] === "");
  const broken = [
    keys.includes("kana") && fullKanaError(f.kana),
    keys.includes("postalCode") && postalCodeError(f.postalCode),
    keys.includes("phone") && phoneNumberError(f.phone),
  ].some(Boolean);
  return missing || broken;
}
