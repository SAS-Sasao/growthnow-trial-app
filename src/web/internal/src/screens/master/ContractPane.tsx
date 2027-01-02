// SC-08 の登録の欄の中身（契約単価・同じ組の履歴）。直せない項目は、欄と同じ場所に値だけを出す
import { useId, useState, type ReactNode } from "react";
import {
  CodeField,
  DateField,
  EMPTY,
  HistoryTable,
  NumberField,
  PaneActions,
  StatusMark,
  formatDate,
  formatMoney,
  type Action,
  type CodeMatch,
  type FieldOption,
} from "../../../../shared";
import { FieldError } from "../../../../shared/parts/FieldError";
import { useWorking } from "../../../../shared/parts/working";
import { institutionCodePicker, lookupInstitution } from "../institutions";
import styles from "./ContractPane.module.css";
import type { ContractForm, ContractRow } from "./contractData";
import { PRICE_RULE, endDateOf, endError } from "./edits";
import { lookupProduct, productCodePicker, type ProductMatch } from "./masterLookups";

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
  /** 差し戻し理由の右上に並べる操作（差し戻す。兼ねる人には 承認して当てる も） */
  actions: readonly Action[];
  offices: readonly FieldOption[];
  nameOf: (userId: string | null | undefined) => string;
  showErrors: boolean;
  /** 理由が空のまま差し戻そうとしたときの欄の誤り */
  rejectError?: string;
  errors: Readonly<Record<string, string>>;
}

const money = (value: number | string | null | undefined) => formatMoney(value, { decimals: 2 });

export function ContractPane(props: ContractPaneProps) {
  const { row, form, onChange, editable, rejectable, offices, showErrors, errors } = props;
  const [institution, setInstitution] = useState<CodeMatch | null>(null);
  const [product, setProduct] = useState<ProductMatch | null>(null);
  const checked = (name: string) => ({ showErrors, error: errors[name] || undefined });

  return (
    <>
      <section aria-label="契約単価" className={styles.fields}>
        {row ? (
          <>
            <Value label="医療機関" value={`${row.institution_code}　${row.institution_name ?? ""}`} />
            <Value label="商品" value={`${row.product_code}　${row.product_name ?? ""}`} />
            <Value label="適用開始日" value={formatDate(row.valid_from)} look="code" />
          </>
        ) : (
          <>
            <CodeField
              label="医療機関"
              subject="医療機関"
              required
              {...checked("institution_code")}
              value={form.institution}
              onChange={(code) => onChange({ institution: code })}
              lookup={lookupInstitution}
              onResolved={setInstitution}
              picker={institutionCodePicker(offices)}
              shortPicker
              hideName
            />
            <Value label="医療機関名" value={institution?.name} />
            <CodeField
              label="商品"
              subject="商品"
              required
              {...checked("product_code")}
              value={form.product}
              onChange={(code) => onChange({ product: code })}
              lookup={lookupProduct}
              onResolved={setProduct}
              picker={productCodePicker}
              shortPicker
              hideName
            />
            <Value label="商品名" value={product?.name} />
            <DateField
              label="適用開始日"
              required
              {...checked("valid_from")}
              value={form.validFrom}
              onChange={(validFrom) => onChange({ validFrom })}
            />
          </>
        )}
        {editable ? (
          <>
            <DateField
              label="適用終了日"
              showErrors={showErrors}
              error={errors.valid_to || endError(form.validFrom, form.validTo)}
              value={form.validTo}
              onChange={(validTo) => onChange({ validTo })}
            />
            <NumberField
              label="契約単価"
              required
              {...checked("contract_price")}
              {...PRICE_RULE}
              commas
              unit="円"
              value={form.price}
              onChange={(price) => onChange({ price })}
            />
          </>
        ) : (
          row && (
            <>
              <Value label="適用終了日" value={formatDate(endDateOf(row.valid_to))} look="code" />
              <Value label="契約単価" value={money(row.contract_price)} look="number" />
            </>
          )
        )}
        <Value label="標準単価" value={money(row ? row.standard_price : product?.standardPrice)} look="number" />
        {row && (
          <Value label="承認状態" value={<StatusMark kind="承認状態" status={row.approval_status} />} look="plain" />
        )}
        {row && (rejectable || row.reject_reason) && <Reason {...props} />}
      </section>
      {row && <History rows={props.history} nameOf={props.nameOf} />}
    </>
  );
}

/** 見るだけの値。欄と同じ高さに置き、入り切らない分は省いて、重ねると全部を出す */
function Value({ label, value, look }: { label: string; value: ReactNode; look?: "code" | "number" | "plain" }) {
  return (
    <dl className={styles.value}>
      <dt>{label}</dt>
      <dd
        className={look === "code" ? styles.code : look === "number" ? styles.number : undefined}
        data-plain={look === "plain" ? "" : undefined}
        title={typeof value === "string" ? value : undefined}
      >
        {value || EMPTY}
      </dd>
    </dl>
  );
}

function Reason({ row, form, onChange, rejectable, actions, rejectError, errors }: ContractPaneProps) {
  const id = useId();
  const { typed } = useWorking();
  const error = rejectError ?? (errors.reject_reason || undefined);
  if (!rejectable) {
    return (
      <div className={styles.reason}>
        <div className={styles.reasonHead}>
          <span id={id}>差し戻し理由</span>
        </div>
        <div className={styles.box} role="group" aria-labelledby={id} tabIndex={0}>
          {row?.reject_reason}
        </div>
      </div>
    );
  }
  return (
    <div className={styles.reason}>
      <div className={styles.reasonHead}>
        <label htmlFor={id}>差し戻し理由</label>
        <PaneActions actions={actions} />
      </div>
      <textarea
        {...typed}
        id={id}
        className={styles.box}
        maxLength={200}
        value={form.rejectReason}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${id}-error` : undefined}
        onChange={(e) => onChange({ rejectReason: e.target.value.replace(/\n/g, " ") })}
      />
      {error && <FieldError id={`${id}-error`} text={error} />}
    </div>
  );
}

function History({ rows, nameOf }: { rows: readonly ContractRow[]; nameOf: ContractPaneProps["nameOf"] }) {
  const id = useId();
  return (
    <section aria-labelledby={id} className={styles.history}>
      <div className={styles.historyHead}>
        <h3 id={id}>同じ組の履歴</h3>
        <span className={styles.total}>全 {rows.length} 件</span>
      </div>
      <HistoryTable
        caption="同じ組の履歴"
        rows={rows}
        rowKey={(r) => r.valid_from}
        columns={[
          { header: "適用開始日", width: 21, look: "code", render: (r) => formatDate(r.valid_from) },
          { header: "契約単価", width: 34, look: "number", render: (r) => money(r.contract_price) },
          { header: "承認状態", width: 23, render: (r) => <StatusMark kind="承認状態" status={r.approval_status} /> },
          { header: "承認者", width: 22, render: (r) => nameOf(r.approved_by) },
        ]}
      />
    </section>
  );
}
