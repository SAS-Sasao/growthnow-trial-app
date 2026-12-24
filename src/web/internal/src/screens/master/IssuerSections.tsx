// SC-36 の区画の中身（発行元・振込先・支払期限）
import { FieldGrid, NumberField, Section, SelectField, TextField, choicesOf } from "../../../../shared";
import { accountNoError, registrationNoError, type IssuerForm } from "./issuerForm";

export interface IssuerSectionsProps {
  form: IssuerForm;
  onChange: (patch: Partial<IssuerForm>) => void;
  showErrors: boolean;
  /** API が返した項目ごとの誤り */
  errors: Readonly<Record<string, string>>;
}

export function IssuerSections({ form, onChange, showErrors, errors }: IssuerSectionsProps) {
  const checked = (name: string) => ({ required: true, showErrors, error: errors[name] || undefined });
  return (
    <>
      <Section title="発行元">
        <FieldGrid>
          <TextField label="発行元名" {...checked("issuer_name")} maxLength={100}
            value={form.issuerName} onChange={(issuerName) => onChange({ issuerName })} />
          <TextField label="郵便番号" {...checked("postal_code")} code maxLength={8}
            value={form.postalCode} onChange={(postalCode) => onChange({ postalCode })} />
          <TextField label="住所" {...checked("address")} maxLength={200} size={40}
            value={form.address} onChange={(address) => onChange({ address })} />
          <TextField label="電話番号" {...checked("phone_no")} type="tel" code maxLength={20}
            value={form.phoneNo} onChange={(phoneNo) => onChange({ phoneNo })} />
          <TextField label="適格請求書登録番号" {...checked("registration_no")} check={registrationNoError} hint="T と 13 桁の数字" code
            maxLength={14} value={form.registrationNo} onChange={(registrationNo) => onChange({ registrationNo })} />
        </FieldGrid>
      </Section>
      <Section title="振込先">
        <FieldGrid>
          <TextField label="振込先銀行名" {...checked("bank_name")} maxLength={60}
            value={form.bankName} onChange={(bankName) => onChange({ bankName })} />
          <TextField label="振込先支店名" {...checked("bank_branch_name")} maxLength={60}
            value={form.bankBranchName} onChange={(bankBranchName) => onChange({ bankBranchName })} />
          <SelectField label="預金種別" {...checked("deposit_type")} placeholder="選んでください" options={choicesOf(["普通", "当座"])}
            value={form.depositType} onChange={(depositType) => onChange({ depositType })} />
          <TextField label="口座番号" {...checked("account_no")} check={accountNoError} hint="半角の数字" code maxLength={8}
            inputMode="numeric" value={form.accountNo} onChange={(accountNo) => onChange({ accountNo })} />
          <TextField label="口座名義" {...checked("account_holder")} maxLength={100}
            value={form.accountHolder} onChange={(accountHolder) => onChange({ accountHolder })} />
        </FieldGrid>
      </Section>
      <Section title="支払期限">
        <FieldGrid>
          <NumberField label="支払期限月数" {...checked("payment_due_months")} min={0} unit="か月後の月の末日"
            hint="締め日の属する月の何か月後の月の末日を支払期限にするか" value={form.paymentDueMonths}
            onChange={(paymentDueMonths) => onChange({ paymentDueMonths })} />
        </FieldGrid>
      </Section>
    </>
  );
}
