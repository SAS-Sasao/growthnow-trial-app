// SC-21 契約単価のタブ（API-057）
import { useNavigate } from "react-router";
import {
  CodeField,
  DataTable,
  DateField,
  MultiSelectField,
  SearchPanel,
  SelectField,
  StatusMark,
  APPROVAL_STATUSES,
  choicesOf,
  formatDate,
  formatMoney,
  todayJst,
  type DateRange,
} from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useListSearch } from "../../../../shared/app/listSearch";
import { screenPath } from "../../../../shared/app/paths";
import type { Page } from "../../../../shared/app/types";
import { institutionCodePicker, lookupInstitution } from "../institutions";
import { PAGE_SIZE, type Columns, type TabProps, type TabView } from "./listCommon";
import { userNameOf } from "./masterCodes";
import { lookupProduct, productCodePicker } from "./masterLookups";
import { BRANCH_MANAGER, hasRole } from "./masterRoles";
import type { CodeItem, ContractPriceRow } from "./masterTypes";

interface Conditions {
  institution: string;
  product: string;
  validOn: string;
  from: DateRange;
  statuses: string[];
  enteredBy: string;
}

/** 営業所長は承認待ち（入力）を探すのが既定 */
const defaultsFor = (manager: boolean) => (): Conditions => ({
  institution: "",
  product: "",
  validOn: todayJst(),
  from: { from: "", to: "" },
  statuses: manager ? ["入力"] : [],
  enteredBy: "",
});

const fetchContractPrices = (c: Conditions, page: number) =>
  request<Page<ContractPriceRow>>("/api/internal/contract-prices", {
    query: {
      institution_code: c.institution,
      product_code: c.product,
      valid_on: c.validOn,
      valid_from_from: c.from.from,
      valid_from_to: c.from.to,
      approval_status: c.statuses,
      entered_by: c.enteredBy,
      page,
      size: PAGE_SIZE,
    },
  });

const endOf = (validTo: string | null | undefined) => (!validTo || validTo === "9999-12-31" ? undefined : formatDate(validTo));

const columns = (employees: readonly CodeItem[]): Columns<ContractPriceRow> => [
  { key: "institution", header: "医療機関名", width: 200, pinned: true, render: (r) => r.institution_name ?? r.institution_code },
  { key: "product", header: "商品名", width: 200, render: (r) => r.product_name ?? r.product_code },
  { key: "from", header: "適用開始日", width: 110, render: (r) => formatDate(r.valid_from) },
  { key: "to", header: "適用終了日", width: 110, render: (r) => endOf(r.valid_to) },
  { key: "price", header: "契約単価", width: 120, align: "end", render: (r) => formatMoney(r.contract_price) },
  { key: "status", header: "承認状態", width: 110, render: (r) => <StatusMark kind="承認状態" status={r.approval_status} /> },
  { key: "entered", header: "入力者", width: 110, render: (r) => userNameOf(employees, r.entered_by) || undefined },
  { key: "approved", header: "承認者", width: 110, render: (r) => userNameOf(employees, r.approved_by) || undefined },
  { key: "reason", header: "差し戻し理由", width: 200, render: (r) => r.reject_reason },
];

export function useContractPriceTab(props: TabProps & { offices: readonly CodeItem[]; employees: readonly CodeItem[] }): TabView {
  const { offices, employees } = props;
  const navigate = useNavigate();
  const list = useListSearch<Conditions, ContractPriceRow>({
    key: "master-contract-prices",
    defaults: defaultsFor(hasRole(props.roles, BRANCH_MANAGER)),
    fetch: fetchContractPrices,
    onError: props.onError,
    enabled: props.active,
  });
  const { cond, setCond } = list;
  const users = employees.filter((e) => e.user_id).map((e) => ({ value: e.user_id as string, label: e.name }));
  const officeOptions = offices.map((o) => ({ value: o.code, label: o.name }));

  const search = (
    <SearchPanel
      key="contract-prices"
      primary
      searching={list.searching}
      onSearch={() => {
        props.onSearch();
        list.search(cond);
      }}
      onClear={list.clear}
      dateRanges={[{ label: "適用開始日", value: cond.from, onChange: (from) => setCond({ ...cond, from }) }]}
    >
      <CodeField
        label="医療機関"
        subject="医療機関"
        value={cond.institution}
        onChange={(institution) => setCond({ ...cond, institution })}
        lookup={lookupInstitution}
        picker={institutionCodePicker(officeOptions)}
      />
      <CodeField label="商品" subject="商品" value={cond.product} onChange={(product) => setCond({ ...cond, product })} lookup={lookupProduct} picker={productCodePicker} />
      <DateField label="適用日" hint="この日に当たる契約単価" value={cond.validOn} onChange={(validOn) => setCond({ ...cond, validOn })} />
      <MultiSelectField
        label="承認状態"
        options={choicesOf(APPROVAL_STATUSES.map((s) => s.value))}
        values={cond.statuses}
        onChange={(statuses) => setCond({ ...cond, statuses })}
      />
      <SelectField label="入力者" placeholder="指定なし" options={users} value={cond.enteredBy} onChange={(enteredBy) => setCond({ ...cond, enteredBy })} />
    </SearchPanel>
  );

  const open = (r: ContractPriceRow) => {
    const query = new URLSearchParams({ institution: r.institution_code, product: r.product_code, from: r.valid_from });
    navigate(`${screenPath("SC-08")}?${query}`);
  };

  const table = (
    <DataTable
      key="contract-prices"
      caption="契約単価の一覧"
      subject="契約単価"
      columns={columns(employees)}
      rows={list.rows}
      total={list.total}
      page={list.query.page}
      pageSize={PAGE_SIZE}
      onPageChange={list.goPage}
      loading={list.loading}
      overLimit={list.over}
      rowKey={(r) => `${r.institution_code}|${r.product_code}|${r.valid_from}`}
      onActivate={props.canOpen ? open : undefined}
    />
  );
  return { search, list: table };
}
