// SC-36 の入力の値と、送る形・画面の確認（API-110・111）
import { numberError, phoneNumberError, postalCodeError } from "../../../../shared/validation";

/** API-110。登録していなければ registered が偽で、項目と版は空 */
export interface Issuer {
  registered: boolean;
  issuer_name?: string | null;
  postal_code?: string | null;
  address?: string | null;
  phone_no?: string | null;
  registration_no?: string | null;
  bank_name?: string | null;
  bank_branch_name?: string | null;
  deposit_type?: "普通" | "当座" | null;
  account_no?: string | null;
  account_holder?: string | null;
  payment_due_months?: number | null;
  version?: number | null;
}

export interface IssuerForm {
  issuerName: string;
  postalCode: string;
  address: string;
  phoneNo: string;
  registrationNo: string;
  bankName: string;
  bankBranchName: string;
  depositType: string;
  accountNo: string;
  accountHolder: string;
  paymentDueMonths: string;
}

/** 支払期限月数の初めの値は 1（締め日の翌月の末日。DC-159） */
export const EMPTY_ISSUER: IssuerForm = {
  issuerName: "",
  postalCode: "",
  address: "",
  phoneNo: "",
  registrationNo: "",
  bankName: "",
  bankBranchName: "",
  depositType: "",
  accountNo: "",
  accountHolder: "",
  paymentDueMonths: "1",
};

export const ISSUER_FIELDS = Object.keys(EMPTY_ISSUER) as (keyof IssuerForm)[];

export function issuerFormOf(found: Issuer): IssuerForm {
  if (!found.registered) return EMPTY_ISSUER;
  return {
    issuerName: found.issuer_name ?? "",
    postalCode: found.postal_code ?? "",
    address: found.address ?? "",
    phoneNo: found.phone_no ?? "",
    registrationNo: found.registration_no ?? "",
    bankName: found.bank_name ?? "",
    bankBranchName: found.bank_branch_name ?? "",
    depositType: found.deposit_type ?? "",
    accountNo: found.account_no ?? "",
    accountHolder: found.account_holder ?? "",
    paymentDueMonths: String(found.payment_due_months ?? 1),
  };
}

export const registrationNoError = (value: string): string | undefined =>
  value === "" || /^T\d{13}$/.test(value) ? undefined : "T と 13 桁の数字で入れてください。";

export const accountNoError = (value: string): string | undefined =>
  /^\d*$/.test(value) ? undefined : "半角の数字で入れてください。";

export const issuerValid = (form: IssuerForm): boolean =>
  !Object.values(form).includes("") &&
  !postalCodeError(form.postalCode) &&
  !phoneNumberError(form.phoneNo) &&
  !registrationNoError(form.registrationNo) &&
  !accountNoError(form.accountNo) &&
  !numberError(form.paymentDueMonths, { min: 0 });

export const issuerBody = (form: IssuerForm, version: number | null | undefined) => ({
  version: version ?? undefined,
  issuer_name: form.issuerName,
  postal_code: form.postalCode,
  address: form.address,
  phone_no: form.phoneNo,
  registration_no: form.registrationNo,
  bank_name: form.bankName,
  bank_branch_name: form.bankBranchName,
  deposit_type: form.depositType,
  account_no: form.accountNo,
  account_holder: form.accountHolder,
  payment_due_months: Number(form.paymentDueMonths),
});

/** API の項目の名前。直した欄の、API が返した誤りを消すために使う */
export const API_NAMES: Readonly<Record<keyof IssuerForm, string>> = {
  issuerName: "issuer_name",
  postalCode: "postal_code",
  address: "address",
  phoneNo: "phone_no",
  registrationNo: "registration_no",
  bankName: "bank_name",
  bankBranchName: "bank_branch_name",
  depositType: "deposit_type",
  accountNo: "account_no",
  accountHolder: "account_holder",
  paymentDueMonths: "payment_due_months",
};
