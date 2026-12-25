// SC-06 の医療機関の本体（基本・Web 注文と EDI・請求の設定）の入力と登録・変更（API-040・041）
import { useState } from "react";
import { useNavigate } from "react-router";
import { message } from "../../../../shared";
import { request, type ApiError } from "../../../../shared/app/api";
import { screenPath } from "../../../../shared/app/paths";
import { institutionUrl, type Block, type BlockContext, type Texts } from "./block";
import {
  BASIC_KEYS,
  BILLING_KEYS,
  EMPTY_INSTITUTION,
  WEB_KEYS,
  createBody,
  formOf,
  hasProblem,
  merged,
  updateBody,
  type FormKey,
} from "./institutionForm";
import { BasicSection, WebSection } from "./InstitutionBasic";
import { BillingSection } from "./InstitutionBilling";
import { useDraft } from "./masterDraft";
import { ACCOUNTING, IT_ADMIN, SALES_ADMIN, hasRole } from "./masterRoles";
import type { CodeItem } from "./masterTypes";
import { BILLING_TYPE_MISMATCH, CLOSING_GROUP_MISMATCH } from "./institutionText";

const BASE_TEXTS: Texts = {
  CLOSING_GROUP_MISMATCH,
  BILLING_TYPE_MISMATCH,
  MASTER_NOT_FOUND: message("MSG-C22", { 対象: "請求先か担当営業所か担当営業" }),
};
const EDI_DUPLICATE = message("MSG-C16", { 対象: "EDI 取引先コード" });

/** 登録の重なりは、どちらのコードか API が返した項目で決める */
function createTexts(ediCode: string): (error: ApiError) => Texts {
  return (error) => {
    const target =
      "edi_partner_code" in error.fields ? "EDI 取引先コード" : ediCode && !("institution_code" in error.fields) ? "医療機関コードか EDI 取引先コード" : "医療機関コード";
    return { ...BASE_TEXTS, DUPLICATE_KEY: message("MSG-C16", { 対象: target }) };
  };
}

export function useInstitutionMain(
  context: BlockContext,
  roles: readonly string[],
  offices: readonly CodeItem[],
  employees: readonly CodeItem[],
): Block {
  const { detail, operate } = context;
  const navigate = useNavigate();
  const isNew = detail === null;
  const draft = useDraft(detail ? formOf(detail) : EMPTY_INSTITUTION);
  const [showErrors, setShowErrors] = useState(false);
  const salesAdmin = hasRole(roles, SALES_ADMIN);
  const can = {
    basic: salesAdmin,
    web: salesAdmin || hasRole(roles, IT_ADMIN),
    // 登録のときだけは営業事務も入れる。登録の後は経理だけ
    billing: hasRole(roles, ACCOUNTING) || (isNew && salesAdmin),
  };
  const errors = context.errorsOf("main");
  const part = { form: draft.form, set: draft.set, showErrors, errors };
  const editableKeys: FormKey[] = [...(can.basic ? BASIC_KEYS : []), ...(can.web ? WEB_KEYS : [])];

  const check = (value: typeof draft.form, keys: readonly FormKey[]) => {
    if (!hasProblem(value, keys)) return true;
    setShowErrors(true);
    context.invalid();
    return false;
  };

  const create = () => {
    if (!check(draft.form, [...BASIC_KEYS, ...WEB_KEYS, ...BILLING_KEYS])) return;
    const { code, ediCode } = draft.form;
    operate(
      "main",
      async () => {
        await request("/api/internal/institutions", { method: "POST", body: createBody(draft.form) });
        navigate(`${screenPath("SC-06")}?code=${encodeURIComponent(code)}`, { replace: true });
        return message("MSG-C13", { 対象: "医療機関" }).text;
      },
      createTexts(ediCode),
    );
  };

  const update = (keys: readonly FormKey[], subject: string) => {
    if (!detail) return;
    const value = merged(draft.saved, draft.form, keys);
    if (!check(value, keys)) return;
    operate(
      "main",
      async () => {
        await request(institutionUrl(detail.institution_code), { method: "PUT", body: updateBody(value, detail.version) });
        return message("MSG-C14", { 対象: subject }).text;
      },
      { ...BASE_TEXTS, DUPLICATE_KEY: EDI_DUPLICATE },
      () => draft.settle(keys),
    );
  };

  const actions: Block["actions"] = [];
  const busy = context.busy;
  if (isNew) {
    actions.push({ id: "create", kind: "normal", label: "医療機関を登録", busy, onClick: create });
  } else {
    if (editableKeys.length > 0) {
      actions.push({ id: "change", kind: "normal", label: "医療機関を変更", busy, onClick: () => update(editableKeys, "医療機関") });
    }
    if (can.billing) {
      actions.push({ id: "billing", kind: "normal", label: "請求の設定を変更", busy, onClick: () => update(BILLING_KEYS, "請求の設定") });
    }
  }

  const view = (
    <>
      <BasicSection {...part} editable={can.basic} isNew={isNew} offices={offices} employees={employees} />
      <WebSection {...part} editable={can.web} />
      <BillingSection {...part} editable={can.billing} canRead={hasRole(roles, ACCOUNTING, SALES_ADMIN)} />
    </>
  );
  return { view, actions, dirty: draft.dirty };
}
