// SC-06 与信限度（経理。API-046）
import { useState } from "react";
import { EntryFact, EntryGrid, NumberField, formatDate, formatMoney, message, numberError } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { institutionUrl, type Block, type BlockContext, type TabSection } from "./block";
import { userNameOf } from "./masterCodes";
import { useDraft } from "./masterDraft";
import type { CodeItem } from "./masterTypes";

const RULE = { min: 0, max: 999999999999 };

export function useCreditLimit(context: BlockContext, editable: boolean, employees: readonly CodeItem[]): Block {
  const { detail } = context;
  const limit = detail?.credit_limit;
  const registered = limit?.credit_limit !== undefined && limit.credit_limit !== null;
  const draft = useDraft(
    { amount: registered ? String(limit?.credit_limit) : "" },
    registered ? limit?.version : undefined,
  );
  const [showErrors, setShowErrors] = useState(false);
  const amount = draft.form.amount;
  const section: TabSection = { tab: "与信限度", view: null, dirty: false, errors: 0, revert: () => draft.reset() };
  if (!detail) return { sections: [section], actions: [] };
  const wrong = amount === "" || Boolean(numberError(amount, RULE));
  const error = context.errorsOf("与信限度").credit_limit;

  const submit = () => {
    setShowErrors(true);
    if (wrong) return context.invalid("与信限度を設定");
    // 同じ額でも送る。見直した記録として、サーバーが設定日と設定者を書く
    context.operate(
      "与信限度を設定",
      async () => {
        await request(institutionUrl(detail.institution_code, "/credit-limit"), {
          method: "PUT",
          body: { version: draft.versionOf(["amount"]), credit_limit: Number(amount) },
        });
        return {
          text: message(registered ? "MSG-C14" : "MSG-C13", { 対象: "与信限度" }).text,
          target: `${detail.institution_name}（${detail.institution_code}）`,
        };
      },
      {},
      () => {
        draft.settle(["amount"]);
        setShowErrors(false);
      },
    );
  };

  const view = (
    <EntryGrid
      after={limit?.shared && `この限度は、同じ請求先の ${limit.member_institution_count ?? ""} 医療機関で共有します。`}
    >
      {editable ? (
        <NumberField
          label="与信限度額"
          required
          showErrors={showErrors}
          error={error}
          {...RULE}
          commas
          hint="円・税込"
          value={amount}
          onChange={(next) => {
            draft.set({ amount: next });
            context.fix("与信限度", ["credit_limit"]);
          }}
        />
      ) : (
        <EntryFact label="与信限度額（税込）" value={formatMoney(limit?.credit_limit)} code />
      )}
      <EntryFact label="設定日" value={limit?.set_on && formatDate(limit.set_on)} code />
      <EntryFact label="設定者" value={userNameOf(employees, limit?.set_by)} />
    </EntryGrid>
  );
  const actions: Block["actions"] = editable
    ? [{ id: "credit", kind: "normal", label: "与信限度を設定", short: "設定", busy: context.busy, onClick: submit }]
    : [];
  return {
    sections: [{ ...section, view, dirty: editable && draft.dirty, errors: (showErrors && wrong) || error ? 1 : 0 }],
    actions,
  };
}
