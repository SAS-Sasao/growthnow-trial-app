// 契約単価の行・条件・区画の入力の値と、API の呼び出し（API-057〜061。SC-08・21）。商品と請求先の引き口は masterLookups.ts
import { incomplete } from "../../../../shared/screen/DateEntry";
import type { Version } from "../../../../shared/screen/DraftVersion";
import { numberError, type DateRange, type StatusValue } from "../../../../shared";
import { readAll, request } from "../../../../shared/app/api";
import type { Page } from "../../../../shared/app/types";
import { NO_END, PRICE_RULE, endDateOf, endError } from "./edits";

export interface ContractRow {
  institution_code: string;
  institution_name?: string;
  product_code: string;
  product_name?: string;
  valid_from: string;
  valid_to?: string | null;
  contract_price: number | string;
  standard_price?: number | string | null;
  approval_status: StatusValue<"承認状態">;
  entered_by?: string | null;
  approved_by?: string | null;
  reject_reason?: string | null;
  version: number;
}

export const rowKeyOf = (r: Pick<ContractRow, "institution_code" | "product_code" | "valid_from">) =>
  `${r.institution_code} ${r.product_code} ${r.valid_from}`;

export interface ContractConditions {
  institution: string;
  product: string;
  /** この日に当たる契約単価（SC-21 の適用日） */
  validOn: string;
  validFrom: DateRange;
  statuses: string[];
  enteredBy: string;
}

export const DEFAULT_CONDITIONS: ContractConditions = {
  institution: "",
  product: "",
  validOn: "",
  validFrom: { from: "", to: "" },
  statuses: ["入力" satisfies StatusValue<"承認状態">],
  enteredBy: "",
};

const CONTRACTS = "/api/internal/contract-prices";

export const searchContracts = (c: ContractConditions, page: number, size: number, sort?: string) =>
  request<Page<ContractRow>>(CONTRACTS, {
    query: {
      institution_code: c.institution,
      product_code: c.product,
      valid_on: c.validOn,
      valid_from_from: c.validFrom.from,
      valid_from_to: c.validFrom.to,
      approval_status: c.statuses,
      entered_by: c.enteredBy,
      page,
      size,
      sort,
    },
  });

export interface ContractKey {
  institution: string;
  product: string;
  validFrom: string;
}

export const keyOf = (r: ContractRow): ContractKey => ({
  institution: r.institution_code,
  product: r.product_code,
  validFrom: r.valid_from,
});

/** 同じ医療機関と商品の組の全部の期間（承認状態を問わない） */
export const readPair = ({ institution, product }: ContractKey) =>
  readAll<ContractRow>(CONTRACTS, { institution_code: institution, product_code: product, sort: "valid_from" });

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

export const CONTRACT_FIELDS = Object.keys(EMPTY_CONTRACT) as (keyof ContractForm)[];

export const contractFormOf = (r: ContractRow): ContractForm => ({
  institution: r.institution_code,
  product: r.product_code,
  validFrom: r.valid_from,
  validTo: endDateOf(r.valid_to),
  price: String(Number(r.contract_price)),
  rejectReason: r.reject_reason ?? "",
});

export const contractValid = (form: ContractForm): boolean =>
  ![form.institution, form.product, form.validFrom, form.price].includes("") &&
  !numberError(form.price, PRICE_RULE) &&
  !incomplete(form) &&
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

export const updateContract = (r: ContractRow, form: ContractForm, version: Version) =>
  request(pathOf(r), {
    method: "PUT",
    body: { version, valid_to: form.validTo || NO_END, contract_price: Number(form.price) },
  });

export const approveContract = (r: ContractRow) =>
  request(`${pathOf(r)}/approve`, { method: "POST", body: { version: r.version } });

export const rejectContract = (r: ContractRow, reason: string) =>
  request(`${pathOf(r)}/reject`, { method: "POST", body: { version: r.version, reject_reason: reason } });
