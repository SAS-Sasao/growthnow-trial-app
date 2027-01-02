// 契約単価の検索条件（SC-08・21）と、SC-08 の一覧
import {
  APPROVAL_STATUSES,
  CodeField,
  DataTable,
  DateField,
  MultiSelectField,
  SearchPanel,
  SelectField,
  choicesOf,
  type FieldOption,
} from "../../../../shared";
import { institutionCodePicker, lookupInstitution } from "../institutions";
import { contractColumns } from "./contractColumns";
import { DEFAULT_CONDITIONS, rowKeyOf, type ContractConditions, type ContractRow } from "./contractData";
import { lookupProduct, productCodePicker } from "./masterLookups";

export interface ContractSearchProps {
  cond: ContractConditions;
  onChange: (cond: ContractConditions) => void;
  onSearch: () => void;
  onClear: () => void;
  searching: boolean;
  offices: readonly FieldOption[];
  employees: readonly FieldOption[];
  /** 「探す」がその画面の主な操作（SC-21） */
  primary?: boolean;
  /** 適用日の条件を出す（SC-21） */
  withValidOn?: boolean;
}

/** 「ほかの条件」に入れる条件 */
const moreOf = ({ validFrom, enteredBy }: ContractConditions) => ({ validFrom, enteredBy });

export function ContractSearch({
  cond,
  onChange,
  onSearch,
  onClear,
  searching,
  offices,
  employees,
  primary,
  withValidOn,
}: ContractSearchProps) {
  return (
    <SearchPanel
      primary={primary}
      searching={searching}
      onSearch={onSearch}
      onClear={onClear}
      more={{
        values: moreOf(cond),
        defaults: moreOf(DEFAULT_CONDITIONS),
        dateRanges: [
          { label: "適用開始日", value: cond.validFrom, onChange: (validFrom) => onChange({ ...cond, validFrom }) },
        ],
        children: (
          <SelectField
            label="入力者"
            placeholder="指定なし"
            options={employees}
            value={cond.enteredBy}
            onChange={(enteredBy) => onChange({ ...cond, enteredBy })}
          />
        ),
      }}
    >
      <CodeField
        label="医療機関"
        subject="医療機関"
        value={cond.institution}
        onChange={(institution) => onChange({ ...cond, institution })}
        lookup={lookupInstitution}
        picker={institutionCodePicker(offices)}
        shortPicker
      />
      <CodeField
        label="商品"
        subject="商品"
        value={cond.product}
        onChange={(product) => onChange({ ...cond, product })}
        lookup={lookupProduct}
        picker={productCodePicker}
        shortPicker
      />
      {withValidOn && (
        <DateField label="適用日" value={cond.validOn} onChange={(validOn) => onChange({ ...cond, validOn })} />
      )}
      <MultiSelectField
        label="承認状態"
        options={choicesOf(APPROVAL_STATUSES.map((s) => s.value))}
        values={cond.statuses}
        onChange={(statuses) => onChange({ ...cond, statuses })}
      />
    </SearchPanel>
  );
}

export interface ContractListProps {
  rows: readonly ContractRow[];
  total: number;
  page: number;
  pageSize: number;
  onSizeChange: (size: number) => void;
  onPageChange: (page: number) => void;
  loading: boolean;
  overLimit: boolean;
  unread: boolean;
  selectedKey: string | null;
  onOpen: (row: ContractRow) => void;
  nameOf: (userId: string | null | undefined) => string;
}

export function ContractList({ rows, selectedKey, onOpen, nameOf, page, ...paging }: ContractListProps) {
  return (
    <DataTable
      caption="契約単価の一覧"
      subject="契約単価"
      columns={contractColumns(nameOf)}
      rows={rows}
      page={page}
      fit
      {...paging}
      rowKey={rowKeyOf}
      selection="single"
      selectedKeys={selectedKey ? [selectedKey] : []}
      onSelectionChange={() => {}}
      onActivate={onOpen}
    />
  );
}
