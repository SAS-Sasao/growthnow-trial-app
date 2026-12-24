// SC-21 医療機関のタブ（API-038）
import { useEffect, useRef } from "react";
import { useNavigate, useSearchParams } from "react-router";
import {
  CodeField,
  DataTable,
  MultiSelectField,
  SearchPanel,
  SelectField,
  StatusMark,
  TRADE_STATUSES,
  TextField,
  choicesOf,
  formatDate,
  todayJst,
  type DateRange,
} from "../../../../shared";
import { request, type Query } from "../../../../shared/app/api";
import { useListSearch } from "../../../../shared/app/listSearch";
import { screenPath } from "../../../../shared/app/paths";
import type { Page } from "../../../../shared/app/types";
import { expiryOf, expiryLimit } from "./expiry";
import { PAGE_SIZE, type Columns, type TabProps, type TabView } from "./listCommon";
import { nameOf, optionsOf } from "./masterCodes";
import { billingCodePicker, lookupBilling } from "./masterLookups";
import { ACCOUNTING, SALES_ADMIN, hasRole } from "./masterRoles";
import { CLOSING_DAY_TYPES, INSTITUTION_TYPES, type CodeItem, type InstitutionListRow } from "./masterTypes";

interface Conditions {
  code: string;
  keyword: string;
  types: string[];
  office: string;
  rep: string;
  status: string;
  closing: string;
  billing: string;
  license: DateRange;
}

const defaults = (): Conditions => ({
  code: "",
  keyword: "",
  types: [],
  office: "",
  rep: "",
  status: "取引中",
  closing: "",
  billing: "",
  license: { from: "", to: "" },
});

function fetchInstitutions(c: Conditions, page: number) {
  const query: Query = {
    institution_code: c.code,
    keyword: c.keyword,
    institution_type: c.types,
    office_code: c.office,
    sales_rep_no: c.rep,
    trade_status: c.status,
    closing_day_type: c.closing,
    billing_code: c.billing,
    license_valid_to_from: c.license.from,
    license_valid_to_to: c.license.to,
    page,
    size: PAGE_SIZE,
  };
  return request<Page<InstitutionListRow>>("/api/internal/institutions", { query });
}

/** メニューの「販売許可の期限が近い」件数から来たときは、その条件で探した状態にする（?license=expiring） */
function useExpiringLink(active: boolean, search: (cond: Conditions) => void, setCond: (cond: Conditions) => void) {
  const [params, setParams] = useSearchParams();
  const applied = useRef(false);
  useEffect(() => {
    if (!active || applied.current || params.get("license") !== "expiring") return;
    applied.current = true;
    const cond = { ...defaults(), license: { from: "", to: expiryLimit(todayJst()) } };
    setCond(cond);
    search(cond);
    setParams({}, { replace: true });
  }, [active, params]);
}

function columns(offices: readonly CodeItem[], employees: readonly CodeItem[]): Columns<InstitutionListRow> {
  const today = todayJst();
  return [
    { key: "code", header: "医療機関コード", width: 120, mono: true, render: (r) => r.institution_code },
    { key: "name", header: "医療機関名", width: 220, pinned: true, render: (r) => r.institution_name },
    { key: "type", header: "医療機関種別", width: 110, render: (r) => r.institution_type },
    { key: "office", header: "担当営業所", width: 120, render: (r) => nameOf(offices, r.office_code) },
    { key: "rep", header: "担当営業", width: 110, render: (r) => nameOf(employees, r.sales_rep_no) },
    { key: "closing", header: "締め日区分", width: 100, render: (r) => r.closing_day_type },
    { key: "status", header: "取引状態", width: 110, render: (r) => r.trade_status && <StatusMark kind="取引状態" status={r.trade_status} /> },
    {
      key: "license",
      header: "販売許可の有効期限",
      width: 210,
      render: (r) => {
        const until = r.nearest_license_valid_to;
        if (!until) return undefined;
        const expiry = expiryOf(until, today);
        return (
          <>
            {formatDate(until)} {expiry && <StatusMark kind="販売許可の期限" status={expiry} />}
          </>
        );
      },
    },
  ];
}

export function useInstitutionTab(props: TabProps & { offices: readonly CodeItem[]; employees: readonly CodeItem[] }): TabView {
  const { active, roles, canOpen, offices, employees } = props;
  const navigate = useNavigate();
  const list = useListSearch<Conditions, InstitutionListRow>({
    key: "master-institutions",
    defaults,
    fetch: fetchInstitutions,
    onError: props.onError,
    enabled: active,
  });
  const { cond, setCond } = list;
  useExpiringLink(active, list.search, setCond);
  const usesBilling = hasRole(roles, ACCOUNTING, SALES_ADMIN);

  const search = (
    <SearchPanel
      key="institutions"
      primary
      searching={list.searching}
      onSearch={() => {
        props.onSearch();
        list.search(cond);
      }}
      onClear={list.clear}
      dateRanges={[
        {
          label: "販売許可の有効期限",
          value: cond.license,
          onChange: (license) => setCond({ ...cond, license }),
          shortcuts: [{ label: "60 日以内に切れる", range: (today) => ({ from: "", to: expiryLimit(today) }) }],
        },
      ]}
    >
      <TextField label="医療機関コード" code maxLength={10} value={cond.code} onChange={(code) => setCond({ ...cond, code })} />
      <TextField label="医療機関名" hint="医療機関名かカナの一部" value={cond.keyword} onChange={(keyword) => setCond({ ...cond, keyword })} />
      <MultiSelectField label="医療機関種別" options={choicesOf(INSTITUTION_TYPES)} values={cond.types} onChange={(types) => setCond({ ...cond, types })} />
      <SelectField label="担当営業所" placeholder="指定なし" options={optionsOf(offices, cond.office)} value={cond.office} onChange={(office) => setCond({ ...cond, office })} />
      <SelectField label="担当営業" placeholder="指定なし" options={optionsOf(employees, cond.rep)} value={cond.rep} onChange={(rep) => setCond({ ...cond, rep })} />
      <SelectField label="取引状態" placeholder="指定なし" options={choicesOf(TRADE_STATUSES.map((s) => s.value))} value={cond.status} onChange={(status) => setCond({ ...cond, status })} />
      <SelectField label="締め日区分" placeholder="指定なし" options={choicesOf(CLOSING_DAY_TYPES)} value={cond.closing} onChange={(closing) => setCond({ ...cond, closing })} />
      {usesBilling ? (
        <CodeField label="請求先" subject="請求先" value={cond.billing} onChange={(billing) => setCond({ ...cond, billing })} lookup={lookupBilling()} picker={billingCodePicker} />
      ) : (
        <TextField label="請求先" hint="請求先コード" code maxLength={10} value={cond.billing} onChange={(billing) => setCond({ ...cond, billing })} />
      )}
    </SearchPanel>
  );

  const table = (
    <DataTable
      key="institutions"
      caption="医療機関の一覧"
      subject="医療機関"
      columns={columns(offices, employees)}
      rows={list.rows}
      total={list.total}
      page={list.query.page}
      pageSize={PAGE_SIZE}
      onPageChange={list.goPage}
      loading={list.loading}
      overLimit={list.over}
      rowKey={(r) => r.institution_code}
      onActivate={canOpen ? (r) => navigate(`${screenPath("SC-06")}?code=${encodeURIComponent(r.institution_code)}`) : undefined}
    />
  );
  return { search, list: table };
}
