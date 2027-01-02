// SC-06 90 日未満の了承（営業事務。API-047）
import { useState } from "react";
import {
  DateField,
  EntryFact,
  EntryGrid,
  SelectField,
  TextField,
  choicesOf,
  formatDate,
  message,
  todayJst,
} from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { incomplete } from "../../../../shared/screen/DateEntry";
import { countWrong, institutionUrl, type Block, type BlockContext, type TabSection } from "./block";
import { useDraft } from "./masterDraft";

const FIELDS = ["status", "consentedOn", "title"] as const;

export function useConsent(context: BlockContext, editable: boolean): Block {
  const { detail } = context;
  const consent = detail?.short_expiry_consent;
  const registered = Boolean(consent?.consent_status);
  const draft = useDraft(
    {
      status: consent?.consent_status ?? "",
      consentedOn: consent?.consented_on ?? "",
      title: consent?.consenter_title ?? "",
    },
    registered ? consent?.version : undefined,
  );
  const [showErrors, setShowErrors] = useState(false);
  const section: TabSection = {
    tab: "90 日未満の了承",
    view: null,
    dirty: false,
    errors: 0,
    revert: () => draft.reset(),
  };
  if (!detail) return { sections: [section], actions: [] };
  const { form } = draft;
  const today = todayJst();
  const errors = context.errorsOf("90 日未満の了承");

  const found = {
    consent_status: !form.status,
    consented_on: !form.consentedOn || incomplete(form.consentedOn) || form.consentedOn > today,
    consenter_title: !form.title,
  };
  const wrong = countWrong(errors, showErrors, found);
  const set = (patch: Partial<typeof form>, name: string) => {
    draft.set(patch);
    context.fix("90 日未満の了承", [name]);
  };

  const submit = () => {
    setShowErrors(true);
    if (Object.values(found).some(Boolean)) return context.invalid("了承を登録");
    // 同じ値でも送る。取り直した記録として、サーバーが登録者を書く
    context.operate(
      "了承を登録",
      async () => {
        await request(institutionUrl(detail.institution_code, "/short-expiry-consent"), {
          method: "PUT",
          body: {
            version: draft.versionOf(FIELDS),
            consent_status: form.status,
            consented_on: form.consentedOn,
            consenter_title: form.title,
          },
        });
        return {
          text: message(registered ? "MSG-C14" : "MSG-C13", { 対象: "90 日未満の了承" }).text,
          target: `${detail.institution_name}（${detail.institution_code}）`,
        };
      },
      { MASTER_NOT_FOUND: message("MSG-C22", { 対象: "医療機関" }) },
      () => {
        draft.settle(FIELDS);
        setShowErrors(false);
      },
    );
  };

  const view = editable ? (
    <EntryGrid>
      <SelectField
        label="了承状態"
        required
        showErrors={showErrors}
        error={errors.consent_status}
        placeholder="選んでください"
        options={choicesOf(["了承", "取り下げ"])}
        value={form.status}
        onChange={(status) => set({ status: status as typeof form.status }, "consent_status")}
      />
      <DateField
        label="了承日"
        required
        showErrors={showErrors}
        error={errors.consented_on}
        max={today}
        value={form.consentedOn}
        onChange={(consentedOn) => set({ consentedOn }, "consented_on")}
      />
      <TextField
        label="了承者役職"
        required
        showErrors={showErrors}
        error={errors.consenter_title}
        maxLength={60}
        value={form.title}
        onChange={(title) => set({ title }, "consenter_title")}
      />
    </EntryGrid>
  ) : (
    <EntryGrid>
      <EntryFact label="了承状態" value={form.status} />
      <EntryFact label="了承日" value={form.consentedOn && formatDate(form.consentedOn)} code />
      <EntryFact label="了承者役職" value={form.title} />
    </EntryGrid>
  );
  const actions: Block["actions"] = editable
    ? [{ id: "consent", kind: "normal", label: "了承を登録", short: "登録", busy: context.busy, onClick: submit }]
    : [];
  return { sections: [{ ...section, view, dirty: editable && draft.dirty, errors: wrong }], actions };
}
