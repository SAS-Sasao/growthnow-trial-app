// SC-06 基本（営業事務）と Web 注文と EDI（営業事務・情報システム部）のタブの中身
import {
  CheckField,
  DateField,
  EntryFact,
  EntryGrid,
  EntryWide,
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

export const yesNo = (value: boolean, yes: string, no: string) => (value ? yes : no);

export function BasicSection(
  props: PartProps & { isNew: boolean; offices: readonly CodeItem[]; employees: readonly CodeItem[] },
) {
  const { form, set, editable, showErrors, errors, isNew, offices, employees } = props;
  const stopped = form.tradeStatus === "取引停止";

  if (!editable) {
    return (
      <EntryGrid>
        <EntryFact label="医療機関コード" value={form.code} code />
        <EntryWide span={2}>
          <EntryFact label="医療機関名" value={form.name} />
        </EntryWide>
        <EntryWide span={2}>
          <EntryFact label="医療機関名カナ" value={form.kana} />
        </EntryWide>
        <EntryFact label="医療機関種別" value={form.type} />
        <EntryFact label="担当営業所" value={nameOf(offices, form.office)} />
        <EntryFact label="担当営業" value={nameOf(employees, form.salesRep)} />
        <EntryFact label="郵便番号" value={form.postalCode} code />
        <EntryWide span={2}>
          <EntryFact label="住所" value={form.address} />
        </EntryWide>
        <EntryFact label="電話番号" value={form.phone} code />
        <EntryFact label="預託在庫有無" value={yesNo(form.consignment, "有", "無")} />
        <EntryFact label="取引状態" value={<StatusMark kind="取引状態" status={form.tradeStatus as TradeStatus} />} />
        <EntryFact label="取引停止日" value={form.stoppedOn && formatDate(form.stoppedOn)} code />
      </EntryGrid>
    );
  }
  return (
    <EntryGrid>
      <TextField
        label="医療機関コード"
        required
        showErrors={showErrors}
        error={errors.institution_code}
        code
        maxLength={10}
        readOnly={!isNew}
        value={form.code}
        onChange={(code) => set({ code })}
      />
      <EntryWide span={2}>
        <TextField
          label="医療機関名"
          required
          showErrors={showErrors}
          error={errors.institution_name}
          maxLength={100}
          value={form.name}
          onChange={(name) => set({ name })}
        />
      </EntryWide>
      <EntryWide span={2}>
        <TextField
          label="医療機関名カナ"
          required
          showErrors={showErrors}
          error={errors.institution_name_kana}
          check={fullKanaError}
          maxLength={100}
          value={form.kana}
          onChange={(kana) => set({ kana })}
        />
      </EntryWide>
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
      <SelectField
        label="担当営業所"
        required
        showErrors={showErrors}
        error={errors.office_code}
        placeholder="選んでください"
        options={optionsOf(offices, form.office)}
        value={form.office}
        onChange={(office) => set({ office })}
      />
      <SelectField
        label="担当営業"
        error={errors.sales_rep_no}
        placeholder="指定なし"
        options={optionsOf(employees, form.salesRep)}
        value={form.salesRep}
        onChange={(salesRep) => set({ salesRep })}
      />
      <TextField
        label="郵便番号"
        code
        maxLength={8}
        hint="例: 100-0001"
        check={postalCodeError}
        showErrors={showErrors}
        error={errors.postal_code}
        value={form.postalCode}
        onChange={(postalCode) => set({ postalCode })}
      />
      <EntryWide span={2}>
        <TextField
          label="住所"
          maxLength={200}
          error={errors.address}
          value={form.address}
          onChange={(address) => set({ address })}
        />
      </EntryWide>
      <TextField
        label="電話番号"
        type="tel"
        code
        maxLength={20}
        check={phoneNumberError}
        showErrors={showErrors}
        error={errors.phone_no}
        value={form.phone}
        onChange={(phone) => set({ phone })}
      />
      <CheckField
        label="預託在庫有無"
        text="有"
        hint="病院だけ有にできます。"
        error={errors.consignment_enabled}
        disabled={form.type !== "病院"}
        checked={form.consignment}
        onChange={(consignment) => set({ consignment })}
      />
      <SelectField
        label="取引状態"
        required
        options={choicesOf(TRADE_STATUSES.map((s) => s.value))}
        value={form.tradeStatus}
        onChange={(tradeStatus) => set({ tradeStatus, stoppedOn: tradeStatus === "取引停止" ? form.stoppedOn : "" })}
      />
      <DateField
        label="取引停止日"
        required={stopped}
        disabled={!stopped}
        showErrors={showErrors}
        error={errors.trade_stopped_on}
        value={form.stoppedOn}
        onChange={(stoppedOn) => set({ stoppedOn })}
      />
    </EntryGrid>
  );
}

export function WebSection({ form, set, editable, showErrors, errors }: PartProps) {
  if (!editable) {
    return (
      <EntryGrid>
        <EntryFact label="Web 注文可否" value={yesNo(form.webOrder, "可", "否")} />
        <EntryFact label="EDI 接続有無" value={yesNo(form.edi, "有", "無")} />
        <EntryFact label="EDI 取引先コード" value={form.ediCode} code />
      </EntryGrid>
    );
  }
  return (
    <EntryGrid>
      <CheckField label="Web 注文可否" text="可" checked={form.webOrder} onChange={(webOrder) => set({ webOrder })} />
      <CheckField label="EDI 接続有無" text="有" checked={form.edi} onChange={(edi) => set({ edi })} />
      <TextField
        label="EDI 取引先コード"
        required={form.edi}
        showErrors={showErrors}
        error={errors.edi_partner_code}
        code
        maxLength={20}
        value={form.ediCode}
        onChange={(ediCode) => set({ ediCode })}
      />
    </EntryGrid>
  );
}
