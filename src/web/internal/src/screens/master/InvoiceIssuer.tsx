// SC-36 請求書発行元設定。行は 1 つ。版を付けて保存する
import { useState } from "react";
import { useNavigate } from "react-router";
import { MasterEntryPage, TableSkeleton, message, type Action } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useDirty } from "../../../../shared/app/dirty";
import { backAction } from "../../../../shared/app/discard";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import { screenPath } from "../../../../shared/app/paths";
import { EMPTY_ISSUER, ISSUER_FIELDS, issuerBody, issuerFormOf, issuerValid, type Issuer } from "./issuerForm";
import { IssuerSections } from "./IssuerSections";
import { useDraft } from "./masterDraft";
import { useRecord } from "./useRecord";

const ISSUER = "/api/internal/invoice-issuer";

export function InvoiceIssuerScreen() {
  const navigate = useNavigate();
  const record = useRecord<Issuer>(ISSUER);
  const found = record.data;
  const draft = useDraft(found ? issuerFormOf(found) : EMPTY_ISSUER);
  const [showErrors, setShowErrors] = useState(false);
  useDirty(draft.dirty);

  const save = (current: Issuer) => {
    if (!issuerValid(draft.form)) {
      setShowErrors(true);
      record.failure.invalid();
      return;
    }
    record.operate(
      "issuer",
      async () => {
        await request(ISSUER, { method: "PUT", body: issuerBody(draft.form, current.version) });
        return message("MSG-C14", { 対象: "発行元設定" }).text;
      },
      {},
      () => {
        setShowErrors(false);
        draft.settle(ISSUER_FIELDS);
      },
    );
  };

  const actions: Action[] = [];
  if (found) actions.push({ id: "save", kind: "primary", label: "発行元設定を保存", busy: record.busy, onClick: () => save(found) });
  actions.push(backAction("メニューに戻る", draft.dirty, () => navigate(screenPath("SC-14"))));

  if (record.failure.guide) return <ErrorGuide kind={record.failure.guide} />;

  return (
    <MasterEntryPage
      title="請求書発行元設定"
      alerts={record.failure.notice(() => {
        record.failure.clear();
        void record.reload();
      })}
      actions={actions}
      sections={
        found ? (
          <IssuerSections form={draft.form} onChange={draft.set} showErrors={showErrors} errors={record.errorsOf("issuer")} />
        ) : (
          <TableSkeleton />
        )
      }
    />
  );
}
