// SC-06 与信限度（経理。API-046）
import { useState } from "react";
import { FieldGrid, FieldList, NumberField, Section, formatDate, formatMoney, message, numberError } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { institutionUrl, type Block, type BlockContext } from "./block";
import { userNameOf } from "./masterCodes";
import { useDraft } from "./masterDraft";
import type { CodeItem } from "./masterTypes";

const RULE = { min: 0, max: 999999999999 };

export function useCreditLimit(context: BlockContext, editable: boolean, employees: readonly CodeItem[]): Block {
  const { detail } = context;
  const limit = detail?.credit_limit;
  const registered = limit?.credit_limit !== undefined && limit.credit_limit !== null;
  const draft = useDraft({ amount: registered ? String(limit?.credit_limit) : "" });
  const [showErrors, setShowErrors] = useState(false);
  const amount = draft.form.amount;
  if (!detail) return { view: null, actions: [], dirty: false };

  const submit = () => {
    if (amount === "" || numberError(amount, RULE)) {
      setShowErrors(true);
      context.invalid();
      return;
    }
    context.operate("credit", async () => {
      await request(institutionUrl(detail.institution_code, "/credit-limit"), {
        method: "PUT",
        body: { version: registered ? limit?.version : undefined, credit_limit: Number(amount) },
      });
      return message(registered ? "MSG-C14" : "MSG-C13", { 対象: "与信限度" }).text;
    });
  };

  const shown = [
    { label: "設定日", value: limit?.set_on && formatDate(limit.set_on) },
    { label: "設定者", value: userNameOf(employees, limit?.set_by) },
  ];
  if (limit?.shared) shown.push({ label: "限度の共有", value: `${limit.member_institution_count ?? ""} 医療機関で共有` });

  const view = (
    <Section title="与信限度">
      {editable ? (
        <FieldGrid>
          <NumberField
            label="与信限度額"
            required
            showErrors={showErrors}
            error={context.errorsOf("credit").credit_limit}
            {...RULE}
            unit="円"
            hint={amount && !numberError(amount, RULE) ? `税込 ${formatMoney(amount)}` : "税込"}
            value={amount}
            onChange={(next) => draft.set({ amount: next })}
          />
        </FieldGrid>
      ) : (
        <FieldList items={[{ label: "与信限度額", value: formatMoney(limit?.credit_limit), kind: "number" }]} />
      )}
      <FieldList items={shown} />
    </Section>
  );
  const actions: Block["actions"] = editable
    ? [{ id: "credit", kind: "normal", label: "与信限度を設定", busy: context.busy, onClick: submit }]
    : [];
  return { view, actions, dirty: editable && draft.dirty };
}
