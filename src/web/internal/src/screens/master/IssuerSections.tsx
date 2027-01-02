// SC-36 の区画の中身。左の列に発行元と支払期限、右の列に振込先を置く
import {
  EntryBand,
  EntryColumn,
  EntryColumns,
  EntryPair,
  NumberField,
  SelectField,
  TextField,
  choicesOf,
  phoneNumberError,
  postalCodeError,
} from "../../../../shared";
import { accountNoError, registrationNoError, type IssuerForm } from "./issuerForm";

export interface IssuerSectionsProps {
  form: IssuerForm;
  onChange: (patch: Partial<IssuerForm>) => void;
  showErrors: boolean;
  /** API が返した項目ごとの誤り */
  errors: Readonly<Record<string, string>>;
  /** ほかの人が先に更新したときに渡す */
  onReload?: () => void;
  /** まだ登録していないときの案内 */
  note?: string;
}

export function IssuerSections({ form, onChange, showErrors, errors, onReload, note }: IssuerSectionsProps) {
  const checked = (name: string) => ({ required: true, showErrors, error: errors[name] || undefined });
  return (
    <EntryColumns>
      <EntryColumn>
        <EntryBand title="発行元" onReload={onReload} note={note}>
          <TextField
            label="発行元名"
            {...checked("issuer_name")}
            maxLength={100}
            value={form.issuerName}
            onChange={(issuerName) => onChange({ issuerName })}
          />
          <EntryPair>
            <TextField
              label="郵便番号"
              {...checked("postal_code")}
              check={postalCodeError}
              code
              maxLength={8}
              value={form.postalCode}
              onChange={(postalCode) => onChange({ postalCode })}
            />
            <TextField
              label="電話番号"
              {...checked("phone_no")}
              check={phoneNumberError}
              type="tel"
              code
              maxLength={20}
              value={form.phoneNo}
              onChange={(phoneNo) => onChange({ phoneNo })}
            />
          </EntryPair>
          <TextField
            label="住所"
            {...checked("address")}
            maxLength={200}
            value={form.address}
            onChange={(address) => onChange({ address })}
          />
          <TextField
            label="適格請求書登録番号"
            {...checked("registration_no")}
            check={registrationNoError}
            hint="T と 13 桁の数字"
            code
            maxLength={14}
            value={form.registrationNo}
            onChange={(registrationNo) => onChange({ registrationNo })}
          />
        </EntryBand>
        <EntryBand title="支払期限">
          <NumberField
            label="支払期限月数"
            {...checked("payment_due_months")}
            min={0}
            unit="か月後の月の末日"
            size={4}
            hint="締め日の属する月の何か月後の月の末日を支払期限にするか"
            value={form.paymentDueMonths}
            onChange={(paymentDueMonths) => onChange({ paymentDueMonths })}
          />
        </EntryBand>
      </EntryColumn>
      <EntryColumn>
        <EntryBand title="振込先">
          <TextField
            label="振込先銀行名"
            {...checked("bank_name")}
            maxLength={60}
            value={form.bankName}
            onChange={(bankName) => onChange({ bankName })}
          />
          <TextField
            label="振込先支店名"
            {...checked("bank_branch_name")}
            maxLength={60}
            value={form.bankBranchName}
            onChange={(bankBranchName) => onChange({ bankBranchName })}
          />
          <EntryPair>
            <SelectField
              label="預金種別"
              {...checked("deposit_type")}
              placeholder="選んでください"
              options={choicesOf(["普通", "当座"])}
              value={form.depositType}
              onChange={(depositType) => onChange({ depositType })}
            />
            <TextField
              label="口座番号"
              {...checked("account_no")}
              check={accountNoError}
              hint="半角の数字"
              code
              maxLength={8}
              inputMode="numeric"
              value={form.accountNo}
              onChange={(accountNo) => onChange({ accountNo })}
            />
          </EntryPair>
          <TextField
            label="口座名義"
            {...checked("account_holder")}
            maxLength={100}
            value={form.accountHolder}
            onChange={(accountHolder) => onChange({ accountHolder })}
          />
        </EntryBand>
      </EntryColumn>
    </EntryColumns>
  );
}
