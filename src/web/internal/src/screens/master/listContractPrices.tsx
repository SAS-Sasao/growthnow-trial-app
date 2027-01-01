// SC-21 契約単価のタブ（API-057）。条件と列は SC-08 と同じ部品で組む
import { useNavigate } from "react-router";
import { DataTable, todayJst } from "../../../../shared";
import { useListSearch } from "../../../../shared/app/listSearch";
import { screenPath } from "../../../../shared/app/paths";
import { contractColumns } from "./contractColumns";
import { DEFAULT_CONDITIONS, rowKeyOf, searchContracts, type ContractConditions, type ContractRow } from "./contractData";
import { ContractSearch } from "./ContractSearch";
import { PAGE_SIZE, type TabProps, type TabView } from "./listCommon";
import { userNameOf } from "./masterCodes";
import { BRANCH_MANAGER, hasRole } from "./masterRoles";
import type { CodeItem } from "./masterTypes";

/** 営業所長は承認待ち（入力）を探すのが既定 */
const defaultsFor = (manager: boolean) => (): ContractConditions => ({
  ...DEFAULT_CONDITIONS,
  validOn: todayJst(),
  statuses: manager ? DEFAULT_CONDITIONS.statuses : [],
});

export function useContractPriceTab(props: TabProps & { offices: readonly CodeItem[]; employees: readonly CodeItem[] }): TabView {
  const { offices, employees } = props;
  const navigate = useNavigate();
  const list = useListSearch<ContractConditions, ContractRow>({
    key: "master-contract-prices",
    defaults: defaultsFor(hasRole(props.roles, BRANCH_MANAGER)),
    fetch: (cond, page) => searchContracts(cond, page),
    onError: props.onError,
    enabled: props.active,
  });
  const column = contractColumns((userId) => userNameOf(employees, userId) || undefined);

  const search = (
    <ContractSearch
      key="contract-prices"
      primary
      withValidOn
      cond={list.cond}
      onChange={list.setCond}
      searching={list.searching}
      onSearch={() => {
        props.onSearch();
        list.search(list.cond);
      }}
      onClear={list.clear}
      offices={offices.map((o) => ({ value: o.code, label: o.name }))}
      employees={employees.flatMap((e) => (e.user_id ? [{ value: e.user_id, label: e.name }] : []))}
    />
  );

  const open = (r: ContractRow) => {
    const query = new URLSearchParams({ institution: r.institution_code, product: r.product_code, from: r.valid_from });
    navigate(`${screenPath("SC-08")}?${query}`);
  };

  const table = (
    <DataTable
      key="contract-prices"
      caption="契約単価の一覧"
      subject="契約単価"
      columns={[
        { ...column.institutionName, pinned: true },
        column.productName,
        column.validFrom,
        column.validTo,
        column.contractPrice,
        column.status,
        column.enteredBy,
        column.approvedBy,
        column.rejectReason,
      ]}
      rows={list.rows}
      total={list.total}
      page={list.query.page}
      pageSize={PAGE_SIZE}
      onPageChange={list.goPage}
      loading={list.loading}
      overLimit={list.over}
      rowKey={rowKeyOf}
      onActivate={props.canOpen ? open : undefined}
    />
  );
  return { search, list: table };
}
