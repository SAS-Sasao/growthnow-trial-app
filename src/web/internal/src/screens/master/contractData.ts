// SC-08 の条件・区画の入力の値と、API の呼び出し（API-057〜061）。商品と請求先の引き口は masterLookups.ts
import { numberError, type DateRange, type StatusValue } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import type { Page } from "../../../../shared/app/types";
import { NO_END, PRICE_RULE, endDateOf, endError } from "./edits";

export interface ContractRow {
  institution_code: string;
  institution_name?: string;
  product_code: string;
  product_name?: string;
  valid_from: string;
  valid_to?: string | null;
  contract_price: number;
  standard_price?: number | null;
  approval_status: StatusValue<"承認状態">;
  entered_by?: string;
  approved_by?: string | null;
  /** API-057 の形にはまだ無い（画面の設計は承認日時を出す） */
  approved_at?: string | null;
  reject_reason?: string | null;
  version: number;
}

export const rowKeyOf = (r: ContractRow) => `${r.institution_code} ${r.product_code} ${r.valid_from}`;

export interface ContractConditions {
  institution: string;
  product: string;
  validFrom: DateRange;
  statuses: string[];
  enteredBy: string;
}

export const DEFAULT_CONDITIONS: ContractConditions = {
  institution: "",
  product: "",
  validFrom: { from: "", to: "" },
  statuses: ["入力" satisfies StatusValue<"承認状態">],
  enteredBy: "",
};

export const PAGE_SIZE = 50;
const CONTRACTS = "/api/internal/contract-prices";

export const searchContracts = (c: ContractConditions, page: number) =>
  request<Page<ContractRow>>(CONTRACTS, {
    query: {
      institution_code: c.institution,
      product_code: c.product,
      valid_from_from: c.validFrom.from,
      valid_from_to: c.validFrom.to,
      approval_status: c.statuses,
      entered_by: c.enteredBy,
      page,
      size: PAGE_SIZE,
      sort: "valid_from,institution_code,product_code",
    },
  });

export interface ContractKey {
  institution: string;
  product: string;
  validFrom: string;
}

/** 同じ医療機関と商品の組の全部の期間（承認状態を問わない） */
export const readPair = async ({ institution, product }: ContractKey) =>
  (
    await request<Page<ContractRow>>(CONTRACTS, {
      query: { institution_code: institution, product_code: product, size: 1000, sort: "valid_from" },
    })
  ).items;

export interface ContractForm {
  institution: string;
  product: string;
  validFrom: string;
  validTo: string;
  price: string;
  rejectReason: string;
}

export const EMPTY_CONTRACT: ContractForm = {
  institution: "",
  product: "",
  validFrom: "",
  validTo: "",
  price: "",
  rejectReason: "",
};

export const contractFormOf = (r: ContractRow): ContractForm => ({
  institution: r.institution_code,
  product: r.product_code,
  validFrom: r.valid_from,
  validTo: endDateOf(r.valid_to),
  price: Number(r.contract_price).toFixed(2),
  rejectReason: r.reject_reason ?? "",
});

export const contractValid = (form: ContractForm): boolean =>
  ![form.institution, form.product, form.validFrom, form.price].includes("") &&
  !numberError(form.price, PRICE_RULE) &&
  !endError(form.validFrom, form.validTo);

export const createContract = (form: ContractForm) =>
  request(CONTRACTS, {
    method: "POST",
    body: {
      institution_code: form.institution,
      product_code: form.product,
      valid_from: form.validFrom,
      valid_to: form.validTo || NO_END,
      contract_price: Number(form.price),
    },
  });

const pathOf = (r: ContractRow) =>
  `${CONTRACTS}/${encodeURIComponent(r.institution_code)}/${encodeURIComponent(r.product_code)}/${r.valid_from}`;

export const updateContract = (r: ContractRow, form: ContractForm) =>
  request(pathOf(r), {
    method: "PUT",
    body: { version: r.version, valid_to: form.validTo || NO_END, contract_price: Number(form.price) },
  });

export const approveContract = (r: ContractRow) =>
  request(`${pathOf(r)}/approve`, { method: "POST", body: { version: r.version } });

export const rejectContract = (r: ContractRow, reason: string) =>
  request(`${pathOf(r)}/reject`, { method: "POST", body: { version: r.version, reject_reason: reason } });
