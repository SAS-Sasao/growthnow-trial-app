// SC-36 請求書発行元設定。行は 1 つ。版を付けて保存する
import { useState } from "react";
import { useNavigate } from "react-router";
import { EntrySheet, MasterEntryPage, TableSkeleton, message, type Action } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useDirty } from "../../../../shared/app/dirty";
import { backAction } from "../../../../shared/app/discard";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import { useUnchanged } from "../../../../shared/app/unchanged";
import { screenPath } from "../../../../shared/app/paths";
import {
  API_NAMES,
  EMPTY_ISSUER,
  ISSUER_FIELDS,
  issuerBody,
  issuerFormOf,
  issuerValid,
  type Issuer,
} from "./issuerForm";
import { IssuerSections } from "./IssuerSections";
import { useDraft } from "./masterDraft";
import { useRecord } from "./useRecord";

const ISSUER = "/api/internal/invoice-issuer";
/** MSG-01（SC-36.yaml） */
const NOT_REGISTERED = "発行元はまだ登録されていません。全部の欄を入れて保存してください";

export function InvoiceIssuerScreen() {
  const navigate = useNavigate();
  const record = useRecord<Issuer>(ISSUER);
  const found = record.data;
  const draft = useDraft(found ? issuerFormOf(found) : EMPTY_ISSUER, found?.version);
  const [showErrors, setShowErrors] = useState(false);
  useDirty(draft.dirty);
  const unchanged = useUnchanged(draft.dirty, record.busy);

  const save = () => {
    if (!issuerValid(draft.form)) {
      setShowErrors(true);
      record.invalid("issuer");
      return;
    }
    if (found?.registered && !draft.dirty) return unchanged.tell();
    record.operate(
      "issuer",
      async () => {
        await request(ISSUER, { method: "PUT", body: issuerBody(draft.form, draft.versionOf(ISSUER_FIELDS)) });
        return { text: message("MSG-C14", { 対象: "発行元設定" }).text, target: draft.form.issuerName };
      },
      {},
      () => {
        setShowErrors(false);
        draft.settle(ISSUER_FIELDS);
      },
    );
  };

  const actions: Action[] = [];
  if (found)
    actions.push({
      id: "save",
      kind: "primary",
      label: "発行元設定を保存",
      short: "保存",
      busy: record.busy,
      onClick: save,
    });
  actions.push(backAction("メニューに戻る", draft.dirty, () => navigate(screenPath("SC-14"))));

  if (record.failure.guide) return <ErrorGuide kind={record.failure.guide} />;

  const reload = () =>
    record.reload(() => {
      draft.reset();
      setShowErrors(false);
    });

  return (
    <MasterEntryPage
      title="請求書発行元設定"
      actions={actions}
      notice={unchanged.notice}
      sections={
        found ? (
          <EntrySheet label="請求書発行元設定">
            <IssuerSections
              form={draft.form}
              onChange={(patch) => {
                draft.set(patch);
                record.failure.fix((Object.keys(patch) as (keyof typeof patch)[]).map((key) => API_NAMES[key]));
              }}
              showErrors={showErrors}
              errors={record.errorsOf("issuer")}
              onReload={record.failure.stale ? () => void reload() : undefined}
              note={found.registered ? undefined : NOT_REGISTERED}
            />
          </EntrySheet>
        ) : (
          <TableSkeleton />
        )
      }
    />
  );
}
