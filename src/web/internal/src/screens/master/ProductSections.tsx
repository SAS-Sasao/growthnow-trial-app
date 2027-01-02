// SC-07 の 2 つのタブの中身（商品・単位・管理の要否と、標準単価の履歴）
import {
  CheckField,
  DateField,
  EntryGrid,
  EntrySplit,
  EntryWide,
  HistoryTable,
  NumberField,
  SALES_STATUSES,
  SelectField,
  TextField,
  choicesOf,
  formatDate,
  formatMoney,
} from "../../../../shared";
import { fullKanaError } from "../../../../shared/validation";
import { PRICE_RULE, endDateOf, endError } from "./edits";
import { optionsOf } from "./masterCodes";
import type { CodeItem } from "./masterTypes";
import { gtinError, type PriceForm, type ProductForm, type StandardPriceRow } from "./productForm";
import styles from "./ProductSections.module.css";

export interface ProductSectionsProps {
  isNew: boolean;
  form: ProductForm;
  onChange: (patch: Partial<ProductForm>) => void;
  deviceClasses: readonly CodeItem[];
  taxCategories: readonly CodeItem[];
  showErrors: boolean;
  /** API が返した項目ごとの誤り */
  errors: Readonly<Record<string, string>>;
}

/** 1 つ目のタブ。商品の欄を 4 列で並べ、細い線の下の左に単位、右に管理の要否を置く */
export function ProductSections({
  isNew,
  form,
  onChange,
  deviceClasses,
  taxCategories,
  showErrors,
  errors,
}: ProductSectionsProps) {
  const checked = (name: string) => ({ showErrors, error: errors[name] || undefined });
  const ended = form.salesStatus === "販売終了";
  return (
    <EntryGrid columns={4}>
      <TextField
        label="商品コード"
        required
        {...checked("product_code")}
        code
        maxLength={20}
        readOnly={!isNew}
        value={form.productCode}
        onChange={(productCode) => onChange({ productCode })}
      />
      <EntryWide span={3}>
        <TextField
          label="商品名"
          required
          {...checked("product_name")}
          maxLength={200}
          value={form.productName}
          onChange={(productName) => onChange({ productName })}
        />
      </EntryWide>
      <EntryWide span={2}>
        <TextField
          label="商品名カナ"
          {...checked("product_name_kana")}
          check={fullKanaError}
          maxLength={200}
          value={form.productNameKana}
          onChange={(productNameKana) => onChange({ productNameKana })}
        />
      </EntryWide>
      <EntryWide span={2}>
        <TextField
          label="規格"
          {...checked("specification")}
          maxLength={200}
          value={form.specification}
          onChange={(specification) => onChange({ specification })}
        />
      </EntryWide>
      <EntryWide span={2}>
        <TextField
          label="メーカー名"
          {...checked("maker_name")}
          maxLength={100}
          value={form.makerName}
          onChange={(makerName) => onChange({ makerName })}
        />
      </EntryWide>
      <SelectField
        label="医療機器分類"
        required
        {...checked("class_code")}
        placeholder="選んでください"
        options={optionsOf(deviceClasses, form.classCode)}
        value={form.classCode}
        onChange={(classCode) => onChange({ classCode })}
      />
      <SelectField
        label="税区分"
        required
        {...checked("tax_code")}
        placeholder="選んでください"
        options={optionsOf(taxCategories, form.taxCode)}
        value={form.taxCode}
        onChange={(taxCode) => onChange({ taxCode })}
      />
      <EntryWide span={2}>
        <TextField
          label="GS1 バーコード番号"
          {...checked("gtin")}
          check={gtinError}
          code
          maxLength={14}
          inputMode="numeric"
          value={form.gtin}
          onChange={(gtin) => onChange({ gtin })}
        />
      </EntryWide>
      <SelectField
        label="販売状態"
        required
        {...checked("sales_status")}
        options={choicesOf(SALES_STATUSES.map((s) => s.value))}
        value={form.salesStatus}
        onChange={(v) => onChange({ salesStatus: v as ProductForm["salesStatus"] })}
      />
      <DateField
        label="販売終了日"
        required={ended}
        disabled={!ended}
        {...checked("discontinued_on")}
        value={ended ? form.discontinuedOn : ""}
        onChange={(discontinuedOn) => onChange({ discontinuedOn })}
      />
      <div className={styles.line} />
      <EntryWide span={2}>
        <div role="group" aria-label="単位" className={styles.units}>
          <TextField
            label="販売単位"
            required
            {...checked("sales_unit")}
            maxLength={10}
            value={form.salesUnit}
            onChange={(salesUnit) => onChange({ salesUnit })}
          />
          <TextField
            label="最小単位"
            required
            {...checked("base_unit")}
            maxLength={10}
            value={form.baseUnit}
            onChange={(baseUnit) => onChange({ baseUnit })}
          />
          <NumberField
            label="入数"
            required
            {...checked("units_per_sales_unit")}
            min={1}
            value={form.unitsPerSalesUnit}
            onChange={(unitsPerSalesUnit) => onChange({ unitsPerSalesUnit })}
          />
        </div>
      </EntryWide>
      <EntryWide span={2}>
        <fieldset className={styles.checks}>
          <legend>管理の要否</legend>
          <div>
            <CheckField
              label="ロット番号管理要否"
              text="要"
              checked={form.lotManaged}
              onChange={(lotManaged) => onChange({ lotManaged })}
            />
            <CheckField
              label="シリアル番号管理要否"
              text="要"
              checked={form.serialManaged}
              onChange={(serialManaged) => onChange({ serialManaged })}
            />
            <CheckField
              label="使用期限管理要否"
              text="要"
              checked={form.expiryManaged}
              onChange={(expiryManaged) => onChange({ expiryManaged })}
            />
          </div>
        </fieldset>
      </EntryWide>
    </EntryGrid>
  );
}

export interface PriceSectionProps {
  rows: readonly StandardPriceRow[];
  form: PriceForm;
  onChange: (patch: Partial<PriceForm>) => void;
  showErrors: boolean;
  errors: Readonly<Record<string, string>>;
}

/** 2 つ目のタブ。左の履歴は見るだけで、右の欄で足す */
export function PriceSection({ rows, form, onChange, showErrors, errors }: PriceSectionProps) {
  return (
    <section aria-label="標準単価の履歴" className={styles.fill}>
      <EntrySplit
        title="足す標準単価"
        list={
          <>
            <HistoryTable
              caption="標準単価の履歴"
              rows={rows}
              rowKey={(r) => r.valid_from}
              columns={[
                { header: "適用開始日", width: 30, look: "code", render: (r) => formatDate(r.valid_from) },
                { header: "適用終了日", width: 30, look: "code", render: (r) => formatDate(endDateOf(r.valid_to)) },
                {
                  header: "標準単価（税抜・販売単位あたり）",
                  width: 40,
                  look: "number",
                  render: (r) => formatMoney(r.standard_price, { decimals: 2 }),
                },
              ]}
            />
            <p className={styles.total}>全 {rows.length} 件</p>
          </>
        }
      >
        <DateField
          label="適用開始日"
          required
          showErrors={showErrors}
          error={errors.valid_from || undefined}
          value={form.validFrom}
          onChange={(validFrom) => onChange({ validFrom })}
        />
        <DateField
          label="適用終了日"
          showErrors={showErrors}
          error={errors.valid_to || endError(form.validFrom, form.validTo)}
          value={form.validTo}
          onChange={(validTo) => onChange({ validTo })}
        />
        <NumberField
          label="標準単価"
          required
          showErrors={showErrors}
          error={errors.standard_price || undefined}
          {...PRICE_RULE}
          commas
          unit="円"
          value={form.price}
          onChange={(price) => onChange({ price })}
        />
        <p className={styles.help}>適用終了日を空にすると、終わりの無い単価になります。</p>
      </EntrySplit>
    </section>
  );
}
