// SC-06 医療機関マスタ登録。区画をタブで切り替え、区画ごとに直せる役割が違う。直せない区画は表示だけにする
import { useEffect, useId, useRef, useState } from "react";
import { useNavigate } from "react-router";
import {
  EntrySheet,
  MasterEntryPage,
  SectionTabs,
  TabPanel,
  TableSkeleton,
  type Action,
  type SectionTabsProps,
} from "../../../../shared";
import { useDirty } from "../../../../shared/app/dirty";
import { backAction } from "../../../../shared/app/discard";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import { useUnchanged } from "../../../../shared/app/unchanged";
import { screenPath } from "../../../../shared/app/paths";
import { useMe } from "../../../../shared/app/session";
import { primaryOf } from "../../../../shared/screen/KeyBar";
import { first, saved } from "../../../../shared/screen/SectionTabs";
import { institutionUrl, type BlockContext } from "./block";
import { useCodes } from "./masterCodes";
import { ACCOUNTING, QA, SALES_ADMIN, hasRole } from "./masterRoles";
import type { InstitutionDetail } from "./masterTypes";
import { useConsent } from "./useConsent";
import { useCreditLimit } from "./useCreditLimit";
import { useDestinations } from "./useDestinations";
import { useInstitutionMain } from "./useInstitutionMain";
import { useLicenses } from "./useLicenses";
import { useOpenedCode, useRecord } from "./useRecord";

/** 医療機関を登録するまで押せないタブ */
const AFTER_CREATED = ["与信限度", "販売許可", "90 日未満の了承", "納品先"];

interface EditorProps {
  code: string;
  tab: string;
  onTab: (name: string) => void;
}

function InstitutionEditor({ code, tab, onTab }: EditorProps) {
  const me = useMe();
  const navigate = useNavigate();
  const tabs = useId();
  const record = useRecord<InstitutionDetail>(code ? institutionUrl(code) : "");
  const offices = useCodes("sales-offices");
  const employees = useCodes("employees");
  const centers = useCodes("distribution-centers");
  const licenseTypes = useCodes("license-types");
  const { data: detail, failure, failures } = record;
  const context: BlockContext = {
    code,
    detail,
    busy: record.busy,
    operate: record.operate,
    errorsOf: record.errorsOf,
    invalid: record.invalid,
    openCreated: (next) => record.openCreated(institutionUrl(next)),
    unchanged: () => unchanged.tell(),
    fix: record.fix,
  };
  const salesAdmin = hasRole(me.roles, SALES_ADMIN);

  const blocks = {
    main: useInstitutionMain(context, me.roles, offices, employees),
    credit: useCreditLimit(context, hasRole(me.roles, ACCOUNTING), employees),
    license: useLicenses(context, hasRole(me.roles, QA), licenseTypes, employees),
    consent: useConsent(context, salesAdmin),
    destination: useDestinations(context, salesAdmin, centers),
  };
  const all = Object.values(blocks);
  // タブの順は画面の設計の区画の順（与信限度と販売許可は、了承と納品先より前）
  const sections = all.flatMap((block) => block.sections);
  const edited = sections.filter((s) => s.dirty).map((s) => s.tab);
  useDirty(edited.length > 0);
  const open = sections.find((s) => s.tab === tab);
  const unchanged = useUnchanged(edited.join(), tab, open?.row, record.busy);

  // 操作が失敗したら、誤りのある最初のタブを開く。エラーの窓を閉じると、その中の最初の誤りの欄へ戻る
  const seen = useRef(failures);
  const wrong = sections.find((s) => s.errors > 0)?.tab;
  useEffect(() => {
    if (seen.current === failures) return;
    seen.current = failures;
    if (wrong) onTab(wrong);
  }, [failures, wrong, onTab]);

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  // 帯に出すのは、開いているタブの操作だけ。どれが主な操作かは KeyBar.ts の表で決まる
  const primary = primaryOf({ screen: "SC-06", selected: code || null, tab, roles: me.roles, row: open?.row });
  const own = all.find((block) => open && block.sections.includes(open))?.actions ?? [];
  const actions: Action[] = record.loading
    ? []
    : [
        ...all
          .flatMap((block) => block.actions)
          .filter((a) => a.label === primary)
          .map((a): Action => ({ ...a, kind: "primary", confirm: undefined })),
        ...own.filter((a) => a.fkey === "F2"),
      ];
  actions.push(backAction("一覧へ戻る", edited, () => navigate(screenPath("SC-21"))));

  /** 読み直すと、失敗した操作が保存するタブだけを最新の中身に替える */
  const reload = () => {
    const { refresh } = saved({ dirty: edited, action: record.failed, result: "reload" });
    record.reload(() => {
      for (const section of sections) if (refresh.includes(section.tab)) section.revert();
    });
  };

  const sectionTabs: SectionTabsProps = {
    id: tabs,
    label: "医療機関の区画",
    tabs: sections.map((s) => ({
      name: s.tab,
      input: s.dirty,
      errors: s.errors,
      disabled: (record.loading && !record.unread) || (!detail && AFTER_CREATED.includes(s.tab)),
    })),
    current: tab,
    onSelect: onTab,
  };

  return (
    <MasterEntryPage
      title="医療機関マスタ登録"
      sectionTabs={sectionTabs}
      actions={actions}
      notice={unchanged.notice}
      reading={record.unread}
      sections={
        record.loading && !record.unread ? (
          <TableSkeleton />
        ) : (
          <EntrySheet
            no={code || "新規"}
            title={detail?.institution_name ?? "医療機関"}
            onReload={(detail || record.unread) && failure.stale ? reload : undefined}
          >
            <SectionTabs {...sectionTabs} />
            {sections.map((s) => (
              <TabPanel key={s.tab} tabs={tabs} name={s.tab} current={tab}>
                {s.view}
              </TabPanel>
            ))}
          </EntrySheet>
        )
      }
    />
  );
}

export function InstitutionScreen() {
  const me = useMe();
  const { code, key } = useOpenedCode();
  // 登録すると登録した医療機関を変更で開くが、開いているタブは変えない
  const [tab, setTab] = useState(() => first({ screen: "SC-06", roles: me.roles }));
  // 新しく登録できるのは営業事務だけ
  if (!code && !hasRole(me.roles, SALES_ADMIN)) return <ErrorGuide kind="forbidden" />;
  return <InstitutionEditor key={key} code={code} tab={tab} onTab={setTab} />;
}
