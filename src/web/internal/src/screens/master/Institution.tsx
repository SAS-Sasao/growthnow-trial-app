// SC-06 医療機関マスタ登録。区画ごとに直せる役割が違い、直せない区画は表示だけにする
import { useNavigate, useSearchParams } from "react-router";
import { MasterEntryPage, TableSkeleton, message, type Action } from "../../../../shared";
import { useDirty } from "../../../../shared/app/dirty";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import { screenPath } from "../../../../shared/app/paths";
import { useMe } from "../../../../shared/app/session";
import { institutionUrl, type BlockContext } from "./block";
import { useCodes } from "./masterCodes";
import { ACCOUNTING, IT_ADMIN, QA, SALES_ADMIN, hasRole } from "./masterRoles";
import type { InstitutionDetail } from "./masterTypes";
import { useConsent } from "./useConsent";
import { useCreditLimit } from "./useCreditLimit";
import { useDestinations } from "./useDestinations";
import { useInstitutionMain } from "./useInstitutionMain";
import { useLicenses } from "./useLicenses";
import { useRecord } from "./useRecord";

/** 役割ごとの主な操作（先に当たった役割のものを主の見た目にする） */
function primaryAction(roles: readonly string[], isNew: boolean): string {
  if (isNew) return "create";
  if (hasRole(roles, SALES_ADMIN)) return "change";
  if (hasRole(roles, ACCOUNTING)) return "billing";
  if (hasRole(roles, QA)) return "license-add";
  return hasRole(roles, IT_ADMIN) ? "change" : "";
}

function InstitutionEditor({ code }: { code: string }) {
  const me = useMe();
  const navigate = useNavigate();
  const record = useRecord<InstitutionDetail>(code ? institutionUrl(code) : "");
  const offices = useCodes("sales-offices");
  const employees = useCodes("employees");
  const centers = useCodes("distribution-centers");
  const licenseTypes = useCodes("license-types");
  const detail = record.data;
  const context: BlockContext = {
    code,
    detail,
    busy: record.busy,
    operate: record.operate,
    errorsOf: record.errorsOf,
    invalid: record.failure.invalid,
  };
  const salesAdmin = hasRole(me.roles, SALES_ADMIN);

  const main = useInstitutionMain(context, me.roles, offices, employees);
  const credit = useCreditLimit(context, hasRole(me.roles, ACCOUNTING), employees);
  const licenses = useLicenses(context, hasRole(me.roles, QA), licenseTypes, employees);
  const consent = useConsent(context, salesAdmin);
  const destinations = useDestinations(context, salesAdmin, centers);
  const blocks = [main, credit, licenses, consent, destinations];
  const dirty = blocks.some((block) => block.dirty);
  useDirty(dirty);

  if (record.failure.guide) return <ErrorGuide kind={record.failure.guide} />;

  const primary = primaryAction(me.roles, code === "");
  const actions: Action[] = record.loading
    ? []
    : blocks.flatMap((block) => block.actions).map((action) => (action.id === primary && action.kind === "normal" ? { ...action, kind: "primary" } : action));
  actions.push({
    id: "back",
    kind: "back",
    label: "一覧へ戻る",
    onClick: () => navigate(screenPath("SC-21")),
    confirm: dirty ? { message: message("MSG-C12").text, confirmLabel: "捨てて戻る", cancelLabel: "戻らない" } : undefined,
  });

  return (
    <MasterEntryPage
      title="医療機関マスタ登録"
      number={code ? { label: "医療機関コード", value: code } : undefined}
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
            {main.view}
            {credit.view}
            {licenses.view}
            {consent.view}
            {destinations.view}
          </>
        )
      }
    />
  );
}

export function InstitutionScreen() {
  const me = useMe();
  const [params] = useSearchParams();
  const code = params.get("code") ?? "";
  // 新しく登録できるのは営業事務だけ
  if (!code && !hasRole(me.roles, SALES_ADMIN)) return <ErrorGuide kind="forbidden" />;
  return <InstitutionEditor key={code} code={code} />;
}
