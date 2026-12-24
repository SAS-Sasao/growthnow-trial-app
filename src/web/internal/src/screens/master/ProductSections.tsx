// SC-07 の区画の中身（商品・単位・管理の要否・標準単価の履歴）
import {
  CheckField,
  DataTable,
  DateField,
  FieldGrid,
  NumberField,
  SALES_STATUSES,
  Section,
  SelectField,
  TextField,
  choicesOf,
  formatDate,
  formatMoney,
  type RemoteColumn,
} from "../../../../shared";
import { fullKanaError } from "../../../../shared/validation";
import { PRICE_RULE, endDateOf, endError } from "./edits";
import { optionsOf } from "./masterCodes";
import type { CodeItem } from "./masterTypes";
import { gtinError, type PriceForm, type ProductForm, type StandardPriceRow } from "./productForm";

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

export function ProductSections(props: ProductSectionsProps) {
  return (
    <>
      <ProductSection {...props} />
      <UnitSection {...props} />
      <ManagementSection {...props} />
    </>
  );
}

function ProductSection({ isNew, form, onChange, deviceClasses, taxCategories, showErrors, errors }: ProductSectionsProps) {
  const checked = (name: string) => ({ showErrors, error: errors[name] || undefined });
  return (
    <Section title="商品">
      <FieldGrid>
        <TextField label="商品コード" required={isNew} {...checked("product_code")} code maxLength={20} readOnly={!isNew}
          value={form.productCode} onChange={(productCode) => onChange({ productCode })} />
        <TextField label="商品名" required {...checked("product_name")} maxLength={200}
          value={form.productName} onChange={(productName) => onChange({ productName })} />
        <TextField label="商品名カナ" hint="全角カタカナ" {...checked("product_name_kana")} check={fullKanaError} maxLength={200}
          value={form.productNameKana} onChange={(productNameKana) => onChange({ productNameKana })} />
        <TextField label="規格" maxLength={200} value={form.specification} onChange={(specification) => onChange({ specification })} />
        <TextField label="メーカー名" maxLength={100} value={form.makerName} onChange={(makerName) => onChange({ makerName })} />
        <SelectField label="医療機器分類" required {...checked("class_code")} placeholder="選んでください"
          options={optionsOf(deviceClasses,form.classCode)} value={form.classCode} onChange={(classCode) => onChange({ classCode })} />
        <TextField label="GS1 バーコード番号" hint="数字 14 桁まで" {...checked("gtin")} check={gtinError} code maxLength={14}
          inputMode="numeric" value={form.gtin} onChange={(gtin) => onChange({ gtin })} />
        <SelectField label="税区分" required {...checked("tax_code")} placeholder="選んでください"
          options={optionsOf(taxCategories,form.taxCode)} value={form.taxCode} onChange={(taxCode) => onChange({ taxCode })} />
        <SelectField label="販売状態" required {...checked("sales_status")} options={choicesOf(SALES_STATUSES.map((s) => s.value))}
          value={form.salesStatus} onChange={(v) => onChange({ salesStatus: v as ProductForm["salesStatus"] })} />
        {form.salesStatus === "販売終了" && (
          <DateField label="販売終了日" required {...checked("discontinued_on")}
            value={form.discontinuedOn} onChange={(discontinuedOn) => onChange({ discontinuedOn })} />
        )}
      </FieldGrid>
    </Section>
  );
}

function UnitSection({ form, onChange, showErrors, errors }: ProductSectionsProps) {
  const checked = (name: string) => ({ showErrors, error: errors[name] || undefined });
  return (
    <Section title="単位">
      <FieldGrid>
        <TextField label="販売単位" required {...checked("sales_unit")} maxLength={10}
          value={form.salesUnit} onChange={(salesUnit) => onChange({ salesUnit })} />
        <TextField label="最小単位" required {...checked("base_unit")} maxLength={10}
          value={form.baseUnit} onChange={(baseUnit) => onChange({ baseUnit })} />
        <NumberField label="入数" required {...checked("units_per_sales_unit")} min={1} hint="販売単位 1 つに入る最小単位の数"
          value={form.unitsPerSalesUnit} onChange={(unitsPerSalesUnit) => onChange({ unitsPerSalesUnit })} />
      </FieldGrid>
    </Section>
  );
}

function ManagementSection({ form, onChange }: ProductSectionsProps) {
  return (
    <Section title="管理の要否">
      <FieldGrid>
        <CheckField label="ロット番号管理要否" checked={form.lotManaged} onChange={(lotManaged) => onChange({ lotManaged })} />
        <CheckField label="シリアル番号管理要否" checked={form.serialManaged} onChange={(serialManaged) => onChange({ serialManaged })} />
        <CheckField label="使用期限管理要否" checked={form.expiryManaged} onChange={(expiryManaged) => onChange({ expiryManaged })} />
      </FieldGrid>
    </Section>
  );
}

const PRICE_COLUMNS: (RemoteColumn<StandardPriceRow> & { sortable?: false })[] = [
  { key: "valid_from", header: "適用開始日", width: 130, render: (r) => formatDate(r.valid_from) },
  { key: "valid_to", header: "適用終了日", width: 130, render: (r) => formatDate(endDateOf(r.valid_to)) },
  { key: "standard_price", header: "標準単価", width: 140, align: "end", render: (r) => formatMoney(r.standard_price, { decimals: 2 }) },
];

export interface PriceSectionProps {
  rows: readonly StandardPriceRow[];
  form: PriceForm;
  onChange: (patch: Partial<PriceForm>) => void;
  showErrors: boolean;
  errors: Readonly<Record<string, string>>;
}

export function PriceSection({ rows, form, onChange, showErrors, errors }: PriceSectionProps) {
  return (
    <Section title="標準単価の履歴">
      <DataTable caption="標準単価の履歴" subject="標準単価" columns={PRICE_COLUMNS} rows={rows} rowKey={(r) => r.valid_from} />
      <FieldGrid>
        <DateField label="適用開始日" required showErrors={showErrors} error={errors.valid_from || undefined}
          value={form.validFrom} onChange={(validFrom) => onChange({ validFrom })} />
        <DateField label="適用終了日" hint="終わりが無いときは空のまま" error={errors.valid_to || endError(form.validFrom, form.validTo)}
          value={form.validTo} onChange={(validTo) => onChange({ validTo })} />
        <NumberField label="標準単価" required showErrors={showErrors} error={errors.standard_price || undefined} {...PRICE_RULE}
          unit="円" hint="販売単位あたり・税抜" value={form.price} onChange={(price) => onChange({ price })} />
      </FieldGrid>
    </Section>
  );
}
