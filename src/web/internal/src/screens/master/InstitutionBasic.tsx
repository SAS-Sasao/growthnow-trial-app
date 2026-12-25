// SC-06 基本（営業事務）と Web 注文と EDI（営業事務・情報システム部）の区画
import {
  CheckField,
  DateField,
  FieldGrid,
  FieldList,
  Section,
  SelectField,
  StatusMark,
  TRADE_STATUSES,
  TextField,
  choicesOf,
  formatDate,
  fullKanaError,
  phoneNumberError,
  postalCodeError,
} from "../../../../shared";
import type { InstitutionForm } from "./institutionForm";
import { nameOf, optionsOf } from "./masterCodes";
import { INSTITUTION_TYPES, type CodeItem, type TradeStatus } from "./masterTypes";

export interface PartProps {
  form: InstitutionForm;
  set: (patch: Partial<InstitutionForm>) => void;
  editable: boolean;
  showErrors: boolean;
  errors: Readonly<Record<string, string>>;
}

const yesNo = (value: boolean) => (value ? "はい" : "いいえ");

export function BasicSection(props: PartProps & { isNew: boolean; offices: readonly CodeItem[]; employees: readonly CodeItem[] }) {
  const { form, set, editable, showErrors, errors, isNew, offices, employees } = props;
  const hospital = form.type === "病院";

  if (!editable) {
    return (
      <Section title="基本">
        <FieldList
          items={[
            { label: "医療機関コード", value: form.code, kind: "code" },
            { label: "医療機関名", value: form.name },
            { label: "医療機関名カナ", value: form.kana },
            { label: "医療機関種別", value: form.type },
            { label: "担当営業所", value: nameOf(offices, form.office) },
            { label: "担当営業", value: nameOf(employees, form.salesRep) },
            { label: "郵便番号", value: form.postalCode, kind: "code" },
            { label: "住所", value: form.address },
            { label: "電話番号", value: form.phone, kind: "code" },
            { label: "預託在庫有無", value: yesNo(form.consignment) },
            { label: "取引状態", value: <StatusMark kind="取引状態" status={form.tradeStatus as TradeStatus} /> },
            { label: "取引停止日", value: form.stoppedOn && formatDate(form.stoppedOn) },
          ]}
        />
      </Section>
    );
  }
  return (
    <Section title="基本">
      <FieldGrid>
        <TextField label="医療機関コード" required showErrors={showErrors} error={errors.institution_code} code maxLength={10} readOnly={!isNew} value={form.code} onChange={(code) => set({ code })} />
        <TextField label="医療機関名" required showErrors={showErrors} error={errors.institution_name} maxLength={100} value={form.name} onChange={(name) => set({ name })} />
        <TextField label="医療機関名カナ" required showErrors={showErrors} error={errors.institution_name_kana} check={fullKanaError} maxLength={100} value={form.kana} onChange={(kana) => set({ kana })} />
        <SelectField
          label="医療機関種別"
          required
          showErrors={showErrors}
          error={errors.institution_type}
          placeholder="選んでください"
          options={choicesOf(INSTITUTION_TYPES)}
          value={form.type}
          // 預託在庫は病院だけに置くので、病院でなくなったら「無」に戻す
          onChange={(type) => set(type === "病院" ? { type } : { type, consignment: false })}
        />
        <SelectField label="担当営業所" required showErrors={showErrors} error={errors.office_code} placeholder="選んでください" options={optionsOf(offices, form.office)} value={form.office} onChange={(office) => set({ office })} />
        <SelectField label="担当営業" error={errors.sales_rep_no} placeholder="指定なし" options={optionsOf(employees, form.salesRep)} value={form.salesRep} onChange={(salesRep) => set({ salesRep })} />
        <TextField label="郵便番号" code maxLength={8} hint="例: 100-0001" check={postalCodeError} showErrors={showErrors} error={errors.postal_code} value={form.postalCode} onChange={(postalCode) => set({ postalCode })} />
        <TextField label="住所" maxLength={200} error={errors.address} value={form.address} onChange={(address) => set({ address })} />
        <TextField label="電話番号" type="tel" code maxLength={20} check={phoneNumberError} showErrors={showErrors} error={errors.phone_no} value={form.phone} onChange={(phone) => set({ phone })} />
        <CheckField label="預託在庫有無" hint="病院だけ有にできます。" error={errors.consignment_enabled} disabled={!hospital} checked={form.consignment} onChange={(consignment) => set({ consignment })} />
        <SelectField label="取引状態" required options={choicesOf(TRADE_STATUSES.map((s) => s.value))} value={form.tradeStatus} onChange={(tradeStatus) => set({ tradeStatus, stoppedOn: tradeStatus === "取引停止" ? form.stoppedOn : "" })} />
        {form.tradeStatus === "取引停止" && (
          <DateField label="取引停止日" required showErrors={showErrors} error={errors.trade_stopped_on} value={form.stoppedOn} onChange={(stoppedOn) => set({ stoppedOn })} />
        )}
      </FieldGrid>
    </Section>
  );
}

export function WebSection({ form, set, editable, showErrors, errors }: PartProps) {
  if (!editable) {
    return (
      <Section title="Web 注文と EDI">
        <FieldList
          items={[
            { label: "Web 注文可否", value: yesNo(form.webOrder) },
            { label: "EDI 接続有無", value: yesNo(form.edi) },
            { label: "EDI 取引先コード", value: form.ediCode, kind: "code" },
          ]}
        />
      </Section>
    );
  }
  return (
    <Section title="Web 注文と EDI">
      <FieldGrid>
        <CheckField label="Web 注文可否" checked={form.webOrder} onChange={(webOrder) => set({ webOrder })} />
        <CheckField label="EDI 接続有無" checked={form.edi} onChange={(edi) => set({ edi })} />
        <TextField label="EDI 取引先コード" required={form.edi} showErrors={showErrors} error={errors.edi_partner_code} code maxLength={20} value={form.ediCode} onChange={(ediCode) => set({ ediCode })} />
      </FieldGrid>
    </Section>
  );
}
