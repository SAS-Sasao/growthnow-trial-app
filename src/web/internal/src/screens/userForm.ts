// SC-22 の区画の入力の値。読んだ中身との差で、変えたかと確認の文を決める
import { incomplete } from "../../../shared/screen/DateEntry";
import { same, type Version } from "../../../shared/screen/DraftVersion";
import type { UserDetail, UserType } from "../../../shared/app/types";

export interface UserForm {
  userType: UserType;
  loginId: string;
  employeeNo: string;
  employeeName: string;
  officeCode: string;
  email: string;
  employmentStatus: "在籍" | "退職";
  retiredOn: string;
  contactName: string;
  departmentName: string;
  contactEmail: string;
  institutionCode: string;
  invoiceRecipient: boolean;
  contactStatus: "担当中" | "担当外";
  roles: string[];
}

export const EMPTY_FORM: UserForm = {
  userType: "社員",
  loginId: "",
  employeeNo: "",
  employeeName: "",
  officeCode: "",
  email: "",
  employmentStatus: "在籍",
  retiredOn: "",
  contactName: "",
  departmentName: "",
  contactEmail: "",
  institutionCode: "",
  invoiceRecipient: false,
  contactStatus: "担当中",
  roles: [],
};

/** サーバーが誤りを返すときの項目の名前 */
export const API_NAMES: Partial<Record<keyof UserForm, string>> = {
  loginId: "login_id",
  employeeNo: "employee_no",
  employeeName: "employee_name",
  officeCode: "office_code",
  retiredOn: "retired_on",
  contactName: "contact_name",
  contactEmail: "email",
  institutionCode: "institution_code",
  roles: "role_codes",
};

export function formOf(detail: UserDetail): UserForm {
  const { employee, contact } = detail;
  return {
    userType: detail.user_type,
    loginId: detail.login_id,
    employeeNo: detail.employee_no ?? "",
    employeeName: employee?.employee_name ?? "",
    officeCode: employee?.office_code ?? "",
    email: employee?.email ?? "",
    employmentStatus: employee?.employment_status ?? "在籍",
    retiredOn: employee?.retired_on ?? "",
    contactName: contact?.contact_name ?? "",
    departmentName: contact?.department_name ?? "",
    contactEmail: contact?.email ?? "",
    institutionCode: contact?.institution_code ?? "",
    invoiceRecipient: contact?.invoice_recipient ?? false,
    contactStatus: contact?.contact_status ?? "担当中",
    roles: detail.roles.map((r) => r.role_code),
  };
}

/** 役割を除いた項目が変わったか（役割は別の操作で割り当てる） */
export function fieldsChanged(form: UserForm, saved: UserForm): boolean {
  return JSON.stringify({ ...form, roles: [] }) !== JSON.stringify({ ...saved, roles: [] });
}

/** 値が同じでも、保存するとサーバーが利用を止めるか、請求書の受取をやめる（退職か担当外の人） */
export const stopsOnSave = (form: UserForm, active: boolean): boolean =>
  form.userType === "社員"
    ? form.employmentStatus === "退職" && active
    : form.contactStatus === "担当外" && (active || form.invoiceRecipient);

export function isDirtyForm(form: UserForm, saved: UserForm): boolean {
  return fieldsChanged(form, saved) || [...form.roles].sort().join() !== [...saved.roles].sort().join();
}

/**
 * 操作の後に読み直した値（loaded）へ、まだ送っていない入れかけ（saved から変えた項目）を載せ直す。
 * sent は今の操作で送った項目で、読み直した値にする
 */
export function keepEdits(
  form: UserForm,
  saved: UserForm,
  loaded: UserForm,
  sent: readonly (keyof UserForm)[],
): UserForm {
  const edited = (Object.keys(loaded) as (keyof UserForm)[]).filter(
    (key) => !sent.includes(key) && !same(form[key], saved[key]),
  );
  return { ...loaded, ...Object.fromEntries(edited.map((key) => [key, form[key]])) };
}

/** 利用者を変更のときに送る項目（役割は別の操作） */
export const CHANGE_FIELDS = (Object.keys(EMPTY_FORM) as (keyof UserForm)[]).filter((key) => key !== "roles");

/** 利用者を変更するときに確認の窓へ並べる注意。当たらなければ空（確認しない） */
export function changeCautions(form: UserForm, saved: UserForm): string[] {
  const staff = form.userType === "社員";
  const left = staff
    ? form.employmentStatus === "退職" && saved.employmentStatus !== "退職"
    : form.contactStatus === "担当外" && saved.contactStatus !== "担当外";
  const cautions: string[] = [];
  if (left) cautions.push("この利用者も止まり、今のログインはすべて切れます。");
  else if (staff && form.officeCode !== saved.officeCode)
    cautions.push("見られる範囲が変わるため、今のログインはすべて切れます。");
  if (staff ? form.email !== saved.email : form.contactEmail !== saved.contactEmail) {
    cautions.push(
      "前のアドレスにも変わったことを知らせます。使っていない再設定のリンクと仮のパスワードは使えなくなるので、仮のパスワードの人には発行し直してください。",
    );
  }
  return cautions;
}

/** 必須の項目に、空か途中までの日付があるか。社員のメールアドレスと、登録のときの担当者のメールアドレスは、無いときの扱いを API に任せる（MAIL_NOT_REGISTERED） */
export function missingFields(form: UserForm, isNew: boolean): boolean {
  const required = [form.loginId];
  if (form.userType === "社員") {
    required.push(form.employeeName, form.officeCode);
    if (isNew) required.push(form.employeeNo);
    else if (form.employmentStatus === "退職") required.push(form.retiredOn);
  } else {
    required.push(form.contactName);
    if (isNew) required.push(form.institutionCode);
    else required.push(form.contactEmail);
  }
  return required.some((value) => value === "" || incomplete(value)) || (isNew && form.roles.length === 0);
}

export function createBody(form: UserForm) {
  const common = { user_type: form.userType, login_id: form.loginId, role_codes: form.roles };
  return form.userType === "社員"
    ? {
        ...common,
        employee_no: form.employeeNo,
        employee: { employee_name: form.employeeName, office_code: form.officeCode, email: form.email || undefined },
      }
    : {
        ...common,
        contact: {
          institution_code: form.institutionCode,
          contact_name: form.contactName,
          department_name: form.departmentName || undefined,
          email: form.contactEmail,
          invoice_recipient: form.invoiceRecipient,
        },
      };
}

export function updateBody(form: UserForm, version: Version) {
  const common = { version, login_id: form.loginId };
  return form.userType === "社員"
    ? {
        ...common,
        employee: {
          employee_name: form.employeeName,
          office_code: form.officeCode,
          email: form.email,
          employment_status: form.employmentStatus,
          retired_on: form.employmentStatus === "退職" ? form.retiredOn : undefined,
        },
      }
    : {
        ...common,
        contact: {
          contact_name: form.contactName,
          department_name: form.departmentName,
          email: form.contactEmail,
          invoice_recipient: form.contactStatus === "担当外" ? false : form.invoiceRecipient,
          contact_status: form.contactStatus,
        },
      };
}
