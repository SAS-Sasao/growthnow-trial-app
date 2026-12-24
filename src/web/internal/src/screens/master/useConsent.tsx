// SC-06 90 日未満の了承（営業事務。API-047）
import { useState } from "react";
import { DateField, FieldGrid, FieldList, Section, SelectField, TextField, choicesOf, formatDate, message, todayJst } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { institutionUrl, type Block, type BlockContext } from "./block";
import { useDraft } from "./masterDraft";

export function useConsent(context: BlockContext, editable: boolean): Block {
  const { detail } = context;
  const consent = detail?.short_expiry_consent;
  const registered = Boolean(consent?.consent_status);
  const draft = useDraft({
    status: consent?.consent_status ?? "",
    consentedOn: consent?.consented_on ?? "",
    title: consent?.consenter_title ?? "",
  });
  const [showErrors, setShowErrors] = useState(false);
  if (!detail) return { view: null, actions: [], dirty: false };
  const { form } = draft;
  const today = todayJst();
  const errors = context.errorsOf("consent");

  const submit = () => {
    if (!form.status || !form.consentedOn || !form.title || form.consentedOn > today) {
      setShowErrors(true);
      context.invalid();
      return;
    }
    context.operate(
      "consent",
      async () => {
        await request(institutionUrl(detail.institution_code, "/short-expiry-consent"), {
          method: "PUT",
          body: {
            version: registered ? consent?.version : undefined,
            consent_status: form.status,
            consented_on: form.consentedOn,
            consenter_title: form.title,
          },
        });
        return message(registered ? "MSG-C14" : "MSG-C13", { 対象: "90 日未満の了承" }).text;
      },
      { MASTER_NOT_FOUND: message("MSG-C22", { 対象: "医療機関" }) },
    );
  };

  const view = (
    <Section title="90 日未満の了承">
      {editable ? (
        <FieldGrid>
          <SelectField label="了承状態" required showErrors={showErrors} error={errors.consent_status} placeholder="選んでください" options={choicesOf(["了承", "取り下げ"])} value={form.status} onChange={(status) => draft.set({ status: status as typeof form.status })} />
          <DateField label="了承日" required showErrors={showErrors} error={errors.consented_on} max={today} value={form.consentedOn} onChange={(consentedOn) => draft.set({ consentedOn })} />
          <TextField label="了承者役職" required showErrors={showErrors} error={errors.consenter_title} maxLength={60} value={form.title} onChange={(title) => draft.set({ title })} />
        </FieldGrid>
      ) : (
        <FieldList
          items={[
            { label: "了承状態", value: form.status },
            { label: "了承日", value: form.consentedOn && formatDate(form.consentedOn) },
            { label: "了承者役職", value: form.title },
          ]}
        />
      )}
    </Section>
  );
  const actions: Block["actions"] = editable
    ? [{ id: "consent", kind: "normal", label: "了承を登録", busy: context.busy, onClick: submit }]
    : [];
  return { view, actions, dirty: editable && draft.dirty };
}
