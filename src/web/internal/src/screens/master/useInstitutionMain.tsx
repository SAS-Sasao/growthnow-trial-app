// SC-06 の医療機関の本体（基本・Web 注文と EDI・請求の設定）の入力と登録・変更（API-040・041）
import { useState } from "react";
import { useNavigate } from "react-router";
import { message } from "../../../../shared";
import { request, type ApiError } from "../../../../shared/app/api";
import { screenPath } from "../../../../shared/app/paths";
import { RETURN_KEYS, useReturnRow } from "../../../../shared/parts/returnRow";
import { institutionUrl, type Block, type BlockContext, type Texts } from "./block";
import {
  API_NAMES,
  BASIC_KEYS,
  BILLING_KEYS,
  EMPTY_INSTITUTION,
  WEB_KEYS,
  createBody,
  formOf,
  merged,
  problems,
  updateBody,
  type FormKey,
} from "./institutionForm";
import { BasicSection, WebSection } from "./InstitutionBasic";
import { BillingSection } from "./InstitutionBilling";
import { useDraft } from "./masterDraft";
import { REGISTERED } from "./useRecord";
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
      "edi_partner_code" in error.fields
        ? "EDI 取引先コード"
        : ediCode && !("institution_code" in error.fields)
          ? "医療機関コードか EDI 取引先コード"
          : "医療機関コード";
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
  const [, setReturnRow] = useReturnRow(RETURN_KEYS.institutions);
  const isNew = detail === null;
  const draft = useDraft(detail ? formOf(detail) : EMPTY_INSTITUTION, detail?.version);
  /** 押した操作が保存する項目。誤りは、その項目にだけ出す */
  const [asked, setAsked] = useState<readonly FormKey[]>([]);
  const salesAdmin = hasRole(roles, SALES_ADMIN);
  const can = {
    basic: salesAdmin,
    web: salesAdmin || hasRole(roles, IT_ADMIN),
    // 登録のときだけは営業事務も入れる。登録の後は経理だけ
    billing: hasRole(roles, ACCOUNTING) || (isNew && salesAdmin),
  };
  const part = {
    form: draft.form,
    set: (patch: Partial<typeof draft.form>) => {
      draft.set(patch);
      const names = (Object.keys(patch) as FormKey[]).map((key) => API_NAMES[key]);
      for (const tab of ["基本", "Web 注文と EDI", "請求の設定"]) context.fix(tab, names);
    },
  };
  const editableKeys: FormKey[] = [...(can.basic ? BASIC_KEYS : []), ...(can.web ? WEB_KEYS : [])];

  const check = (action: string, value: typeof draft.form, keys: readonly FormKey[]) => {
    setAsked(keys);
    if (problems(value, keys).length === 0) return true;
    context.invalid(action);
    return false;
  };

  const create = () => {
    const keys = [...BASIC_KEYS, ...WEB_KEYS, ...BILLING_KEYS];
    if (!check("医療機関を登録", draft.form, keys)) return;
    const { code, name, ediCode } = draft.form;
    operate(
      "医療機関を登録",
      async () => {
        await request("/api/internal/institutions", { method: "POST", body: createBody(draft.form) });
        setReturnRow(code);
        context.openCreated(code);
        navigate(`${screenPath("SC-06")}?code=${encodeURIComponent(code)}`, REGISTERED);
        return { text: message("MSG-C13", { 対象: "医療機関" }).text, target: `${name}（${code}）` };
      },
      createTexts(ediCode),
      () => {
        draft.settle(keys);
        setAsked([]);
      },
    );
  };

  const update = (action: string, keys: readonly FormKey[], subject: string) => {
    if (!detail) return;
    const value = merged(draft.saved, draft.form, keys);
    if (!check(action, value, keys)) return;
    if (!draft.dirtyIn(keys)) return context.unchanged();
    operate(
      action,
      async () => {
        await request(institutionUrl(detail.institution_code), {
          method: "PUT",
          body: updateBody(value, draft.versionOf(keys)),
        });
        return { text: message("MSG-C14", { 対象: subject }).text, target: `${value.name}（${value.code}）` };
      },
      { ...BASE_TEXTS, DUPLICATE_KEY: EDI_DUPLICATE },
      () => {
        draft.settle(keys);
        setAsked([]);
      },
    );
  };

  const actions: Block["actions"] = [];
  const busy = context.busy;
  if (isNew) {
    actions.push({ id: "create", kind: "normal", label: "医療機関を登録", short: "登録", busy, onClick: create });
  } else {
    if (editableKeys.length > 0) {
      actions.push({
        id: "change",
        kind: "normal",
        label: "医療機関を変更",
        short: "変更",
        busy,
        onClick: () => update("医療機関を変更", editableKeys, "医療機関"),
      });
    }
    if (can.billing) {
      actions.push({
        id: "billing",
        kind: "normal",
        label: "請求の設定を変更",
        short: "変更",
        busy,
        onClick: () => update("請求の設定を変更", BILLING_KEYS, "請求の設定"),
      });
    }
  }

  const shown = (keys: readonly FormKey[]) => keys.some((key) => asked.includes(key));
  const state = (tab: string, keys: readonly FormKey[], editable: boolean) => {
    const errors = context.errorsOf(tab);
    const wrong = new Set(
      problems(
        draft.form,
        keys.filter((key) => asked.includes(key)),
      ),
    );
    for (const key of keys) if (errors[API_NAMES[key]]) wrong.add(key);
    return {
      dirty: editable && draft.dirtyIn(keys),
      errors: editable ? wrong.size : 0,
      revert: () => draft.reset(keys),
    };
  };
  const sections: Block["sections"] = [
    {
      tab: "基本",
      view: (
        <BasicSection
          {...part}
          errors={context.errorsOf("基本")}
          showErrors={shown(BASIC_KEYS)}
          editable={can.basic}
          isNew={isNew}
          offices={offices}
          employees={employees}
        />
      ),
      ...state("基本", BASIC_KEYS, can.basic),
    },
    {
      tab: "Web 注文と EDI",
      view: (
        <WebSection
          {...part}
          errors={context.errorsOf("Web 注文と EDI")}
          showErrors={shown(WEB_KEYS)}
          editable={can.web}
        />
      ),
      ...state("Web 注文と EDI", WEB_KEYS, can.web),
    },
    {
      tab: "請求の設定",
      view: (
        <BillingSection
          {...part}
          errors={context.errorsOf("請求の設定")}
          showErrors={shown(BILLING_KEYS)}
          editable={can.billing}
          canRead={hasRole(roles, ACCOUNTING, SALES_ADMIN)}
        />
      ),
      ...state("請求の設定", BILLING_KEYS, can.billing),
    },
  ];
  return { sections, actions };
}
