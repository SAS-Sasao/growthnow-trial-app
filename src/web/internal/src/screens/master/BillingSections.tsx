// SC-29 の区画（請求先・結び付いた医療機関・締め日区分を変えた医療機関）
import { useEffect, useState } from "react";
import {
  DataTable,
  FieldGrid,
  Section,
  SelectField,
  TextField,
  choicesOf,
  emailError,
  kanaError,
  phoneNumberError,
  postalCodeError,
} from "../../../../shared";
import { request } from "../../../../shared/app/api";
import type { Page } from "../../../../shared/app/types";
import type { BillingForm } from "./billingForm";
import type { Columns } from "./listCommon";
import { BILLING_TYPES, CLOSING_DAY_TYPES, type BillingDetail, type InstitutionListRow, type LinkedInstitution } from "./masterTypes";

export function BillingFields(props: {
  form: BillingForm;
  set: (patch: Partial<BillingForm>) => void;
  isNew: boolean;
  showErrors: boolean;
  errors: Readonly<Record<string, string>>;
}) {
  const { form, set, isNew, showErrors, errors } = props;
  const corporate = form.type === "法人一括";
  return (
    <Section title="請求先">
      <FieldGrid>
        <TextField label="請求先コード" required showErrors={showErrors} error={errors.billing_code} code maxLength={10} readOnly={!isNew} value={form.code} onChange={(code) => set({ code })} />
        <TextField label="請求先名" required showErrors={showErrors} error={errors.billing_name} maxLength={100} value={form.name} onChange={(name) => set({ name })} />
        <SelectField
          label="請求区分"
          required
          error={errors.billing_type}
          options={choicesOf(BILLING_TYPES)}
          value={form.type}
          onChange={(type) => set(type === "法人一括" ? { type } : { type, closing: "" })}
        />
        <TextField label="宛名部署" error={errors.attention} maxLength={60} value={form.attention} onChange={(attention) => set({ attention })} />
        <TextField label="郵便番号" required showErrors={showErrors} error={errors.postal_code} code maxLength={8} hint="例: 100-0001" check={postalCodeError} value={form.postalCode} onChange={(postalCode) => set({ postalCode })} />
        <TextField label="住所" required showErrors={showErrors} error={errors.address} maxLength={200} value={form.address} onChange={(address) => set({ address })} />
        <TextField label="電話番号" type="tel" code maxLength={20} check={phoneNumberError} showErrors={showErrors} error={errors.phone_no} value={form.phone} onChange={(phone) => set({ phone })} />
        <TextField label="請求書通知メールアドレス" type="email" maxLength={254} check={emailError} showErrors={showErrors} error={errors.invoice_email} value={form.email} onChange={(email) => set({ email })} />
        <TextField label="振込名義カナ" maxLength={100} check={kanaError} showErrors={showErrors} error={errors.payer_name_kana} value={form.kana} onChange={(kana) => set({ kana })} />
        <SelectField
          label="締め日区分"
          required={corporate}
          disabled={!corporate}
          showErrors={showErrors && corporate}
          error={errors.closing_day_type}
          hint={corporate ? "変えると、結び付いた医療機関の締め日区分も同じ値に変わります。" : "医療機関ごとの請求先では、医療機関の締め日区分を使います。"}
          placeholder={corporate ? "選んでください" : "指定なし"}
          options={choicesOf(CLOSING_DAY_TYPES)}
          value={form.closing}
          onChange={(closing) => set({ closing })}
        />
      </FieldGrid>
    </Section>
  );
}

const COLUMNS: Columns<LinkedInstitution> = [
  { key: "code", header: "医療機関コード", width: 130, mono: true, render: (r) => r.institution_code },
  { key: "name", header: "医療機関名", width: 260, pinned: true, render: (r) => r.institution_name },
  { key: "closing", header: "締め日区分", width: 110, render: (r) => r.closing_day_type },
];

function InstitutionTable({ title, rows }: { title: string; rows: readonly LinkedInstitution[] }) {
  return (
    <Section title={title}>
      <DataTable caption={`${title}の一覧`} subject="医療機関" columns={COLUMNS} rows={rows} rowKey={(r) => r.institution_code} />
    </Section>
  );
}

/** API-049 の医療機関には締め日区分が無いので、医療機関検索から引く。引けない行は請求先の値（法人一括） */
function useClosingTypes(billing: BillingDetail): ReadonlyMap<string, InstitutionListRow["closing_day_type"]> {
  const [types, setTypes] = useState(new Map<string, InstitutionListRow["closing_day_type"]>());
  useEffect(() => {
    let alive = true;
    request<Page<InstitutionListRow>>("/api/internal/institutions", { query: { billing_code: billing.billing_code, size: 100 } }).then(
      (found) => alive && setTypes(new Map(found.items.map((row) => [row.institution_code, row.closing_day_type]))),
      () => {},
    );
    return () => {
      alive = false;
    };
  }, [billing]);
  return types;
}

export function LinkedSection({ billing }: { billing: BillingDetail }) {
  const types = useClosingTypes(billing);
  const rows = (billing.institutions ?? []).map((row) => ({
    ...row,
    closing_day_type: types.get(row.institution_code) ?? billing.closing_day_type ?? undefined,
  }));
  return <InstitutionTable title="結び付いた医療機関" rows={rows} />;
}

export function ChangedSection({ rows }: { rows: readonly LinkedInstitution[] }) {
  return rows.length > 0 ? <InstitutionTable title="締め日区分を変えた医療機関" rows={rows} /> : null;
}
