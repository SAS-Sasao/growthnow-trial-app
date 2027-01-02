// SC-29 の区画。左に請求先の入力の欄、右に結び付いた医療機関（締め日区分を変えたときは、変わった医療機関も）
import {
  DataTable,
  EntryAside,
  EntryGrid,
  SelectField,
  TextField,
  choicesOf,
  emailError,
  kanaError,
  phoneNumberError,
  postalCodeError,
} from "../../../../shared";
import type { BillingForm } from "./billingForm";
import type { Columns } from "./listCommon";
import { BILLING_TYPES, CLOSING_DAY_TYPES, type BillingDetail, type LinkedInstitution } from "./masterTypes";

const COLUMNS: Columns<LinkedInstitution> = [
  { key: "code", header: "医療機関コード", width: 118, mono: true, render: (r) => r.institution_code },
  { key: "name", header: "医療機関名", width: 160, pinned: true, stretch: true, render: (r) => r.institution_name },
  { key: "closing", header: "締め日区分", width: 94, render: (r) => r.closing_day_type },
];

const table = (title: string, rows: readonly LinkedInstitution[]) => ({
  title,
  body: (
    <DataTable
      caption={`${title}の一覧`}
      subject="医療機関"
      columns={COLUMNS}
      rows={rows}
      rowKey={(r) => r.institution_code}
      scroll
    />
  ),
});

export interface BillingSectionsProps {
  form: BillingForm;
  set: (patch: Partial<BillingForm>) => void;
  /** null は新しい請求先 */
  billing: BillingDetail | null;
  /** 変更で締め日区分が変わった医療機関 */
  changed: readonly LinkedInstitution[];
  showErrors: boolean;
  errors: Readonly<Record<string, string>>;
}

export function BillingSections({ form, set, billing, changed, showErrors, errors }: BillingSectionsProps) {
  const corporate = form.type === "法人一括";
  const linked = billing
    ? table("結び付いた医療機関", billing.institutions ?? [])
    : { title: "結び付いた医療機関", body: <p>請求先を登録した後、医療機関マスタ登録で結び付けます。</p> };
  return (
    <EntryAside items={changed.length > 0 ? [table("締め日区分を変えた医療機関", changed), linked] : [linked]}>
      <EntryGrid
        columns={2}
        after={billing && corporate && "締め日区分を変えると、結び付いた医療機関の締め日区分も同じ値に変わります。"}
      >
        <TextField
          label="請求先コード"
          required
          showErrors={showErrors}
          error={errors.billing_code}
          code
          maxLength={10}
          readOnly={billing !== null}
          value={form.code}
          onChange={(code) => set({ code })}
        />
        <TextField
          label="請求先名"
          required
          showErrors={showErrors}
          error={errors.billing_name}
          maxLength={100}
          value={form.name}
          onChange={(name) => set({ name })}
        />
        <SelectField
          label="請求区分"
          required
          error={errors.billing_type}
          options={choicesOf(BILLING_TYPES)}
          value={form.type}
          onChange={(type) => set(type === "法人一括" ? { type } : { type, closing: "" })}
        />
        <TextField
          label="宛名部署"
          error={errors.attention}
          maxLength={60}
          value={form.attention}
          onChange={(attention) => set({ attention })}
        />
        <TextField
          label="郵便番号"
          required
          showErrors={showErrors}
          error={errors.postal_code}
          code
          maxLength={8}
          hint="例: 100-0001"
          check={postalCodeError}
          value={form.postalCode}
          onChange={(postalCode) => set({ postalCode })}
        />
        <TextField
          label="住所"
          required
          showErrors={showErrors}
          error={errors.address}
          maxLength={200}
          value={form.address}
          onChange={(address) => set({ address })}
        />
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
        <TextField
          label="請求書通知メールアドレス"
          type="email"
          maxLength={254}
          check={emailError}
          showErrors={showErrors}
          error={errors.invoice_email}
          value={form.email}
          onChange={(email) => set({ email })}
        />
        <TextField
          label="振込名義カナ"
          maxLength={100}
          check={kanaError}
          showErrors={showErrors}
          error={errors.payer_name_kana}
          value={form.kana}
          onChange={(kana) => set({ kana })}
        />
        <SelectField
          label="締め日区分"
          required={corporate}
          disabled={!corporate}
          showErrors={showErrors && corporate}
          error={errors.closing_day_type}
          hint={corporate ? undefined : "医療機関の締め日区分を使います"}
          placeholder={corporate ? "選んでください" : "指定なし"}
          options={choicesOf(CLOSING_DAY_TYPES)}
          value={form.closing}
          onChange={(closing) => set({ closing })}
        />
      </EntryGrid>
    </EntryAside>
  );
}
