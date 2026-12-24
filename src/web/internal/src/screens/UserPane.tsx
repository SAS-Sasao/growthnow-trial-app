// SC-22 の右の区画の中身（利用者・社員・医療機関担当者・役割）
import {
  CheckField,
  CodeField,
  DateField,
  FieldGrid,
  FieldList,
  MultiSelectField,
  Section,
  SelectField,
  StatusMark,
  TextField,
  formatCode,
  formatDate,
  formatDateTime,
  type FieldListItem,
  type FieldOption,
} from "../../../shared";
import type { RoleRow, UserDetail, UserType } from "../../../shared/app/types";
import { institutionCodePicker, lookupInstitution } from "./institutions";
import type { UserForm } from "./userForm";

export interface UserPaneProps {
  /** null は新しい利用者 */
  detail: UserDetail | null;
  form: UserForm;
  onChange: (patch: Partial<UserForm>) => void;
  roles: readonly RoleRow[];
  offices: readonly FieldOption[] | null;
  showErrors: boolean;
  /** API が返した項目ごとの誤り */
  errors: Readonly<Record<string, string>>;
  suspendedOn: string;
  onSuspendedOn: (value: string) => void;
  today: string;
}

const choices = (values: readonly string[]) => values.map((v) => ({ value: v, label: v }));

export function UserPane({ detail, form, onChange, roles, offices, showErrors, errors, suspendedOn, onSuspendedOn, today }: UserPaneProps) {
  const isNew = detail === null;
  const staff = form.userType === "社員";

  const shown: FieldListItem[] = [];
  if (detail) {
    shown.push(
      { label: "利用者 ID", value: detail.user_id, kind: "code" },
      { label: "利用者区分", value: detail.user_type },
      { label: "利用状態", value: <StatusMark kind="利用状態" status={detail.user_status} /> },
    );
    if (detail.contact_no) shown.push({ label: "医療機関担当者番号", value: formatCode(detail.contact_no), kind: "code" });
    if (!staff) shown.push({ label: "多要素認証要否", value: "はい" });
    if (detail.suspended_on) shown.push({ label: "停止日", value: formatDate(detail.suspended_on) });
    if (detail.locked) {
      shown.push(
        { label: "ロックの状態", value: "ロック中" },
        { label: "ロックが解ける時刻", value: formatDateTime(detail.locked_until) },
      );
    }
  }

  return (
    <>
      <Section title="利用者">
        {shown.length > 0 && <FieldList items={shown} />}
        <FieldGrid>
          {isNew && (
            <SelectField
              label="利用者区分"
              required
              value={form.userType}
              onChange={(v) => onChange({ userType: v as UserType, roles: [] })}
              options={choices(["社員", "医療機関担当者"])}
            />
          )}
          <TextField
            label="ログイン ID"
            required
            showErrors={showErrors}
            error={errors.login_id || undefined}
            code
            maxLength={254}
            size={32}
            value={form.loginId}
            onChange={(loginId) => onChange({ loginId })}
          />
        </FieldGrid>
        {detail?.user_status === "利用中" && (
          <FieldGrid>
            <DateField label="停止日" hint="利用者を止めるときに入れます" max={today} value={suspendedOn} onChange={onSuspendedOn} />
          </FieldGrid>
        )}
      </Section>

      {staff ? (
        <Section title="社員">
          <FieldGrid>
            <TextField
              label="社員番号"
              required={isNew}
              showErrors={showErrors}
              error={errors.employee_no || undefined}
              code
              maxLength={10}
              readOnly={!isNew}
              value={form.employeeNo}
              onChange={(employeeNo) => onChange({ employeeNo })}
            />
            <TextField
              label="氏名"
              required
              showErrors={showErrors}
              error={errors.employee_name || undefined}
              maxLength={60}
              value={form.employeeName}
              onChange={(employeeName) => onChange({ employeeName })}
            />
            {offices ? (
              <SelectField
                label="所属営業所"
                required
                showErrors={showErrors}
                error={errors.office_code || undefined}
                placeholder="選んでください"
                options={offices}
                value={form.officeCode}
                onChange={(officeCode) => onChange({ officeCode })}
              />
            ) : (
              <TextField
                label="所属営業所"
                required
                showErrors={showErrors}
                error={errors.office_code || undefined}
                hint="営業所コード"
                code
                maxLength={4}
                value={form.officeCode}
                onChange={(officeCode) => onChange({ officeCode })}
              />
            )}
            <TextField
              label="メールアドレス"
              type="email"
              error={errors.email || undefined}
              maxLength={254}
              value={form.email}
              onChange={(email) => onChange({ email })}
            />
            {!isNew && (
              <SelectField
                label="在籍状態"
                options={choices(["在籍", "退職"])}
                value={form.employmentStatus}
                onChange={(v) =>
                  onChange({ employmentStatus: v as UserForm["employmentStatus"], retiredOn: v === "在籍" ? "" : form.retiredOn })
                }
              />
            )}
            {!isNew && form.employmentStatus === "退職" && (
              <DateField
                label="退職日"
                required
                showErrors={showErrors}
                error={errors.retired_on || undefined}
                value={form.retiredOn}
                onChange={(retiredOn) => onChange({ retiredOn })}
              />
            )}
          </FieldGrid>
        </Section>
      ) : (
        <Section title="医療機関担当者">
          {detail?.contact && (
            <FieldList
              items={[
                { label: "医療機関", value: `${detail.contact.institution_code ?? ""} ${detail.contact.institution_name ?? ""}`.trim() },
              ]}
            />
          )}
          <FieldGrid>
            {isNew && (
              <CodeField
                label="医療機関"
                subject="医療機関"
                required
                showErrors={showErrors}
                error={errors.institution_code || undefined}
                value={form.institutionCode}
                onChange={(institutionCode) => onChange({ institutionCode })}
                lookup={lookupInstitution}
                picker={institutionCodePicker(offices ?? [])}
              />
            )}
            <TextField
              label="氏名"
              required
              showErrors={showErrors}
              error={errors.contact_name || undefined}
              maxLength={60}
              value={form.contactName}
              onChange={(contactName) => onChange({ contactName })}
            />
            <TextField
              label="部署名"
              maxLength={60}
              value={form.departmentName}
              onChange={(departmentName) => onChange({ departmentName })}
            />
            <TextField
              label="メールアドレス"
              type="email"
              required
              showErrors={showErrors && !isNew}
              error={errors.email || undefined}
              maxLength={254}
              value={form.contactEmail}
              onChange={(contactEmail) => onChange({ contactEmail })}
            />
            <CheckField
              label="請求書受取"
              checked={form.invoiceRecipient && form.contactStatus !== "担当外"}
              disabled={form.contactStatus === "担当外"}
              onChange={(invoiceRecipient) => onChange({ invoiceRecipient })}
            />
            {!isNew && (
              <SelectField
                label="担当状態"
                options={choices(["担当中", "担当外"])}
                value={form.contactStatus}
                onChange={(v) => onChange({ contactStatus: v as UserForm["contactStatus"] })}
              />
            )}
          </FieldGrid>
        </Section>
      )}

      <Section title="役割">
        <MultiSelectField
          label="役割の選択"
          required
          showErrors={showErrors}
          error={errors.role_codes || undefined}
          options={roles.filter((r) => r.user_type === form.userType).map((r) => ({ value: r.role_code, label: r.role_name }))}
          values={form.roles}
          onChange={(next) => onChange({ roles: next })}
        />
      </Section>
    </>
  );
}
