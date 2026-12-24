// SC-29 請求先マスタ登録（経理。API-049・050・051）
import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { MasterEntryPage, TableSkeleton, message, type Action } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useDirty } from "../../../../shared/app/dirty";
import { backAction } from "../../../../shared/app/discard";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import type { ScreenText } from "../../../../shared/app/failure";
import { screenPath } from "../../../../shared/app/paths";
import { EMPTY_BILLING, createBody, formOf, hasProblem, updateBody } from "./billingForm";
import { BillingFields, ChangedSection, LinkedSection } from "./BillingSections";
import { useDraft } from "./masterDraft";
import type { BillingDetail, LinkedInstitution } from "./masterTypes";
import { useRecord } from "./useRecord";

/** MSG-07（SC-29.yaml） */
const BILLING_TYPE_MISMATCH: ScreenText = {
  kind: "エラー",
  text: "結び付いた医療機関が 2 つ以上あるため、請求区分を医療機関ごとに変えられません。先に医療機関マスタで、ほかの医療機関の請求先を変えてください",
};
const DUPLICATE = message("MSG-C16", { 対象: "請求先コード" });

const urlOf = (code: string) => `/api/internal/billing-parties/${encodeURIComponent(code)}`;

function BillingEditor({ code }: { code: string }) {
  const navigate = useNavigate();
  const record = useRecord<BillingDetail>(code ? urlOf(code) : "");
  const detail = record.data;
  const draft = useDraft(detail ? formOf(detail) : EMPTY_BILLING);
  const [showErrors, setShowErrors] = useState(false);
  const [changed, setChanged] = useState<readonly LinkedInstitution[]>([]);
  useDirty(draft.dirty);

  if (record.failure.guide) return <ErrorGuide kind={record.failure.guide} />;

  const check = () => {
    if (!hasProblem(draft.form)) return true;
    setShowErrors(true);
    record.failure.invalid();
    return false;
  };

  const create = () => {
    if (!check()) return;
    record.operate(
      "billing",
      async () => {
        await request("/api/internal/billing-parties", { method: "POST", body: createBody(draft.form) });
        navigate(`${screenPath("SC-29")}?code=${encodeURIComponent(draft.form.code)}`, { replace: true });
        return message("MSG-C13", { 対象: "請求先" }).text;
      },
      { DUPLICATE_KEY: DUPLICATE, BILLING_TYPE_MISMATCH },
    );
  };

  const change = (billing: BillingDetail) => {
    if (!check()) return;
    setChanged([]);
    record.operate(
      "billing",
      async () => {
        const result = await request<{ changed_institutions?: LinkedInstitution[] }>(urlOf(code), {
          method: "PUT",
          body: updateBody(draft.form, billing.version),
        });
        setChanged(result.changed_institutions ?? []);
        return message("MSG-C14", { 対象: "請求先" }).text;
      },
      { BILLING_TYPE_MISMATCH },
      () => draft.settle(Object.keys(EMPTY_BILLING) as (keyof typeof EMPTY_BILLING)[]),
    );
  };

  const actions: Action[] = [];
  const busy = record.busy;
  if (!code) actions.push({ id: "create", kind: "primary", label: "請求先を登録", busy, onClick: create });
  else if (detail) actions.push({ id: "change", kind: "primary", label: "請求先を変更", busy, onClick: () => change(detail) });
  actions.push(backAction("一覧へ戻る", draft.dirty, () => navigate(screenPath("SC-21"))));

  return (
    <MasterEntryPage
      title="請求先マスタ登録"
      number={code ? { label: "請求先コード", value: detail ? `${code}　${detail.billing_name}` : code } : undefined}
      alerts={record.failure.notice(() => {
        record.failure.clear();
        void record.reload();
      })}
      actions={actions}
      sections={
        record.loading ? (
          <TableSkeleton />
        ) : (
          <>
            <BillingFields form={draft.form} set={draft.set} isNew={!code} showErrors={showErrors} errors={record.errorsOf("billing")} />
            <ChangedSection rows={changed} />
            {detail && <LinkedSection billing={detail} />}
          </>
        )
      }
    />
  );
}

export function BillingPartyScreen() {
  const [params] = useSearchParams();
  const code = params.get("code") ?? "";
  return <BillingEditor key={code} code={code} />;
}
