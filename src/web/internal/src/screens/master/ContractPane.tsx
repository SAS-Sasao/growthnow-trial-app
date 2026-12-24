// SC-08 の下の区画の中身（契約単価・同じ組の履歴）。直せない欄は読むだけの表示にする
import {
  CodeField,
  DataTable,
  DateField,
  FieldGrid,
  FieldList,
  NumberField,
  Section,
  StatusMark,
  TextField,
  formatDate,
  formatDateTime,
  formatMoney,
  type FieldListItem,
  type FieldOption,
  type RemoteColumn,
} from "../../../../shared";
import { institutionCodePicker, lookupInstitution } from "../institutions";
import type { ContractForm, ContractRow } from "./contractData";
import { PRICE_RULE, endDateOf, endError } from "./edits";
import { lookupProduct, productCodePicker } from "./masterLookups";

export interface ContractPaneProps {
  /** null は新しい契約単価 */
  row: ContractRow | null;
  history: readonly ContractRow[];
  form: ContractForm;
  onChange: (patch: Partial<ContractForm>) => void;
  /** 金額と期間を直せる（営業事務。入力・差し戻し） */
  editable: boolean;
  /** 差し戻し理由を入れられる（営業所長。入力） */
  rejectable: boolean;
  offices: readonly FieldOption[];
  nameOf: (userId: string | null | undefined) => string;
  showErrors: boolean;
  errors: Readonly<Record<string, string>>;
}

export function ContractPane(props: ContractPaneProps) {
  return (
    <>
      <ContractSection {...props} />
      {props.row && <HistorySection history={props.history} nameOf={props.nameOf} />}
    </>
  );
}

function ContractSection({ row, form, onChange, editable, rejectable, offices, showErrors, errors }: ContractPaneProps) {
  const checked = (name: string) => ({ showErrors, error: errors[name] || undefined });
  const shown: FieldListItem[] = [];
  if (row) {
    shown.push(
      { label: "医療機関", value: row.institution_code, kind: "code" },
      { label: "医療機関名", value: row.institution_name },
      { label: "商品", value: row.product_code, kind: "code" },
      { label: "商品名", value: row.product_name },
      { label: "適用開始日", value: formatDate(row.valid_from) },
      { label: "承認状態", value: <StatusMark kind="承認状態" status={row.approval_status} /> },
    );
    if (!editable) {
      shown.push(
        { label: "適用終了日", value: formatDate(endDateOf(row.valid_to)) },
        { label: "契約単価", value: formatMoney(row.contract_price, { decimals: 2 }), kind: "number" },
      );
    }
    if (!rejectable && row.reject_reason) shown.push({ label: "差し戻し理由", value: row.reject_reason });
  }

  return (
    <Section title="契約単価">
      {row && <FieldList items={shown} />}
      <FieldGrid>
        {!row && (
          <>
            <CodeField label="医療機関" subject="医療機関" required {...checked("institution_code")} value={form.institution}
              onChange={(institution) => onChange({ institution })} lookup={lookupInstitution} picker={institutionCodePicker(offices)} />
            <CodeField label="商品" subject="商品" required {...checked("product_code")} value={form.product}
              onChange={(product) => onChange({ product })} lookup={lookupProduct} picker={productCodePicker} />
            <DateField label="適用開始日" required {...checked("valid_from")}
              value={form.validFrom} onChange={(validFrom) => onChange({ validFrom })} />
          </>
        )}
        {editable && (
          <>
            <DateField label="適用終了日" hint="終わりが無いときは空のまま" error={errors.valid_to || endError(form.validFrom, form.validTo)}
              value={form.validTo} onChange={(validTo) => onChange({ validTo })} />
            <NumberField label="契約単価" required {...checked("contract_price")} {...PRICE_RULE} unit="円" hint="販売単位あたり・税抜"
              value={form.price} onChange={(price) => onChange({ price })} />
          </>
        )}
        {rejectable && (
          <TextField label="差し戻し理由" hint="差し戻すときは必須" maxLength={200} size={40} {...checked("reject_reason")}
            value={form.rejectReason} onChange={(rejectReason) => onChange({ rejectReason })} />
        )}
      </FieldGrid>
    </Section>
  );
}

function HistorySection({ history, nameOf }: Pick<ContractPaneProps, "history" | "nameOf">) {
  const columns: (RemoteColumn<ContractRow> & { sortable?: false })[] = [
    { key: "valid_from", header: "適用開始日", width: 110, render: (r) => formatDate(r.valid_from) },
    { key: "valid_to", header: "適用終了日", width: 110, render: (r) => formatDate(endDateOf(r.valid_to)) },
    { key: "contract_price", header: "契約単価", width: 120, align: "end", render: (r) => formatMoney(r.contract_price, { decimals: 2 }) },
    { key: "approval_status", header: "承認状態", width: 110, render: (r) => <StatusMark kind="承認状態" status={r.approval_status} /> },
    { key: "approved_by", header: "承認者", width: 130, render: (r) => nameOf(r.approved_by) },
    { key: "approved_at", header: "承認日時", width: 150, render: (r) => formatDateTime(r.approved_at) },
  ];
  return (
    <Section title="同じ組の履歴">
      <DataTable caption="同じ組の履歴" subject="契約単価" columns={columns} rows={history} rowKey={(r) => r.valid_from} />
    </Section>
  );
}
