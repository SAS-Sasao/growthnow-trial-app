// SC-29 請求先マスタ登録（経理。API-049・050・051）
import { useState } from "react";
import { useNavigate } from "react-router";
import { EntrySheet, MasterEntryPage, TableSkeleton, message, type Action } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useDirty } from "../../../../shared/app/dirty";
import { backAction } from "../../../../shared/app/discard";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import type { ScreenText } from "../../../../shared/app/failure";
import { useUnchanged } from "../../../../shared/app/unchanged";
import { screenPath } from "../../../../shared/app/paths";
import { RETURN_KEYS, useReturnRow } from "../../../../shared/parts/returnRow";
import { API_NAMES, EMPTY_BILLING, createBody, formOf, hasProblem, updateBody } from "./billingForm";
import { BillingSections } from "./BillingSections";
import { useDraft } from "./masterDraft";
import type { BillingDetail, LinkedInstitution } from "./masterTypes";
import { REGISTERED, useOpenedCode, useRecord } from "./useRecord";

/** MSG-07（SC-29.yaml） */
const BILLING_TYPE_MISMATCH: ScreenText = {
  kind: "エラー",
  text: "結び付いた医療機関が 2 つ以上あるため、請求区分を医療機関ごとに変えられません。先に医療機関マスタで、ほかの医療機関の請求先を変えてください",
  field: "billing_type",
};
const DUPLICATE: ScreenText = { ...message("MSG-C16", { 対象: "請求先コード" }), field: "billing_code" };

const BILLING_FIELDS = Object.keys(EMPTY_BILLING) as (keyof typeof EMPTY_BILLING)[];

const urlOf = (code: string) => `/api/internal/billing-parties/${encodeURIComponent(code)}`;

function BillingEditor({ code }: { code: string }) {
  const navigate = useNavigate();
  const [, setReturnRow] = useReturnRow(RETURN_KEYS.billing);
  const record = useRecord<BillingDetail>(code ? urlOf(code) : "");
  const detail = record.data;
  const draft = useDraft(detail ? formOf(detail) : EMPTY_BILLING, detail?.version);
  const [showErrors, setShowErrors] = useState(false);
  const [changed, setChanged] = useState<readonly LinkedInstitution[]>([]);
  useDirty(draft.dirty);
  const unchanged = useUnchanged(draft.dirty, record.busy);

  if (record.failure.guide) return <ErrorGuide kind={record.failure.guide} />;

  const check = () => {
    if (!hasProblem(draft.form)) return true;
    setShowErrors(true);
    record.invalid("billing");
    return false;
  };

  const target = `${draft.form.name}（${draft.form.code}）`;
  const settle = () => {
    draft.settle(BILLING_FIELDS);
    setShowErrors(false);
  };
  const create = () => {
    if (!check()) return;
    record.operate(
      "billing",
      async () => {
        await request("/api/internal/billing-parties", { method: "POST", body: createBody(draft.form) });
        setReturnRow(draft.form.code);
        record.openCreated(urlOf(draft.form.code));
        navigate(`${screenPath("SC-29")}?code=${encodeURIComponent(draft.form.code)}`, REGISTERED);
        return { text: message("MSG-C13", { 対象: "請求先" }).text, target };
      },
      { DUPLICATE_KEY: DUPLICATE, BILLING_TYPE_MISMATCH },
      settle,
    );
  };

  const change = () => {
    if (!check()) return;
    if (!draft.dirty) return unchanged.tell();
    setChanged([]);
    record.operate(
      "billing",
      async () => {
        const result = await request<{ changed_institutions?: LinkedInstitution[] }>(urlOf(code), {
          method: "PUT",
          body: updateBody(draft.form, draft.versionOf(BILLING_FIELDS)),
        });
        setChanged(result.changed_institutions ?? []);
        return { text: message("MSG-C14", { 対象: "請求先" }).text, target };
      },
      { BILLING_TYPE_MISMATCH },
      settle,
    );
  };

  const actions: Action[] = [];
  const busy = record.busy;
  if (!code)
    actions.push({ id: "create", kind: "primary", label: "請求先を登録", short: "登録", busy, onClick: create });
  else if (detail)
    actions.push({ id: "change", kind: "primary", label: "請求先を変更", short: "変更", busy, onClick: change });
  actions.push(backAction("一覧へ戻る", draft.dirty, () => navigate(screenPath("SC-21"))));

  const reload = () =>
    record.reload(() => {
      draft.reset();
      setShowErrors(false);
    });
  const set = (patch: Partial<typeof draft.form>) => {
    draft.set(patch);
    record.failure.fix((Object.keys(patch) as (keyof typeof patch)[]).map((key) => API_NAMES[key]));
  };

  return (
    <MasterEntryPage
      title="請求先マスタ登録"
      actions={actions}
      notice={unchanged.notice}
      reading={record.unread}
      sections={
        record.loading && !record.unread ? (
          <TableSkeleton />
        ) : (
          <EntrySheet
            no={code || "新規"}
            title={detail?.billing_name ?? "請求先"}
            onReload={(detail || record.unread) && record.failure.stale ? () => void reload() : undefined}
          >
            <BillingSections
              form={draft.form}
              set={set}
              billing={detail}
              changed={changed}
              showErrors={showErrors}
              errors={record.errorsOf("billing")}
            />
          </EntrySheet>
        )
      }
    />
  );
}

export function BillingPartyScreen() {
  const { code, key } = useOpenedCode();
  return <BillingEditor key={key} code={code} />;
}
