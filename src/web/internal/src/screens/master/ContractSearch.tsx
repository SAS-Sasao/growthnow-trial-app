// SC-08 の検索条件と一覧
import {
  CodeField,
  DataTable,
  MultiSelectField,
  SearchPanel,
  SelectField,
  StatusMark,
  choicesOf,
  formatDate,
  formatMoney,
  type FieldOption,
  type RemoteColumn,
} from "../../../../shared";
import { APPROVAL_STATUSES } from "../../../../shared/statuses";
import { institutionCodePicker, lookupInstitution } from "../institutions";
import { PAGE_SIZE, rowKeyOf, type ContractConditions, type ContractRow } from "./contractData";
import { endDateOf } from "./edits";
import { lookupProduct, productCodePicker } from "./masterLookups";

export interface ContractSearchProps {
  cond: ContractConditions;
  onChange: (cond: ContractConditions) => void;
  onSearch: () => void;
  onClear: () => void;
  searching: boolean;
  offices: readonly FieldOption[];
  employees: readonly FieldOption[];
}

export function ContractSearch({ cond, onChange, onSearch, onClear, searching, offices, employees }: ContractSearchProps) {
  return (
    <SearchPanel
      searching={searching}
      onSearch={onSearch}
      onClear={onClear}
      dateRanges={[{ label: "適用開始日", value: cond.validFrom, onChange: (validFrom) => onChange({ ...cond, validFrom }) }]}
    >
      <CodeField label="医療機関" subject="医療機関" value={cond.institution}
        onChange={(institution) => onChange({ ...cond, institution })} lookup={lookupInstitution} picker={institutionCodePicker(offices)} />
      <CodeField label="商品" subject="商品" value={cond.product}
        onChange={(product) => onChange({ ...cond, product })} lookup={lookupProduct} picker={productCodePicker} />
      <MultiSelectField label="承認状態" options={choicesOf(APPROVAL_STATUSES.map((s) => s.value))} values={cond.statuses}
        onChange={(statuses) => onChange({ ...cond, statuses })} />
      <SelectField label="入力者" placeholder="指定なし" options={employees} value={cond.enteredBy}
        onChange={(enteredBy) => onChange({ ...cond, enteredBy })} />
    </SearchPanel>
  );
}

export interface ContractListProps {
  rows: readonly ContractRow[];
  total: number;
  page: number;
  onPageChange: (page: number) => void;
  loading: boolean;
  overLimit: boolean;
  selectedKey: string | null;
  onOpen: (row: ContractRow) => void;
  nameOf: (userId: string | null | undefined) => string;
}

export function ContractList({ rows, selectedKey, onOpen, nameOf, page, ...paging }: ContractListProps) {
  const columns: (RemoteColumn<ContractRow> & { sortable?: false })[] = [
    { key: "institution_code", header: "医療機関", width: 110, mono: true, pinned: true, render: (r) => r.institution_code },
    { key: "institution_name", header: "医療機関名", width: 160, render: (r) => r.institution_name },
    { key: "product_code", header: "商品", width: 110, mono: true, render: (r) => r.product_code },
    { key: "product_name", header: "商品名", width: 180, render: (r) => r.product_name },
    { key: "valid_from", header: "適用開始日", width: 110, render: (r) => formatDate(r.valid_from) },
    { key: "valid_to", header: "適用終了日", width: 110, render: (r) => formatDate(endDateOf(r.valid_to)) },
    { key: "contract_price", header: "契約単価", width: 120, align: "end", render: (r) => formatMoney(r.contract_price, { decimals: 2 }) },
    { key: "standard_price", header: "標準単価", width: 120, align: "end", render: (r) => formatMoney(r.standard_price, { decimals: 2 }) },
    { key: "approval_status", header: "承認状態", width: 110, render: (r) => <StatusMark kind="承認状態" status={r.approval_status} /> },
    { key: "entered_by", header: "入力者", width: 130, render: (r) => nameOf(r.entered_by) },
  ];
  return (
    <DataTable
      caption="契約単価の一覧"
      subject="契約単価"
      columns={columns}
      rows={rows}
      page={page}
      pageSize={PAGE_SIZE}
      {...paging}
      rowKey={rowKeyOf}
      selection="single"
      selectedKeys={selectedKey ? [selectedKey] : []}
      onSelectionChange={() => {}}
      onActivate={onOpen}
    />
  );
}
