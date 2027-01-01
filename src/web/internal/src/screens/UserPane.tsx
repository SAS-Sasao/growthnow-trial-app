// SC-22 の右の区画の中身（利用者・社員・医療機関担当者・役割）
import {
  ActionButton,
  CheckField,
  CodeField,
  DateField,
  MultiSelectField,
  PaneFacts,
  PaneGroup,
  PaneOperations,
  PanePair,
  SelectField,
  StatusMark,
  TextField,
  USER_TYPES,
  choicesOf,
  formatCode,
  formatDate,
  formatDateTime,
  type Action,
  type FieldOption,
  type PaneFact,
} from "../../../shared";
import type { RoleRow, UserDetail, UserType } from "../../../shared/app/types";
import { institutionCodePicker, lookupInstitution } from "./institutions";
import type { UserForm } from "./userForm";

/** 選んだ 1 件だけに使う操作。出さない物は渡さない */
export type PaneActions = Partial<Record<"roles" | "temporary" | "unlock" | "resume" | "suspend", Action>>;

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
  actions: PaneActions;
}

/** 見るだけの項目。利用者 ID は欄の見出しに出す */
function factsOf(detail: UserDetail): PaneFact[] {
  const { contact } = detail;
  const facts: PaneFact[] = [
    { label: "利用者区分", value: detail.user_type },
    { label: "利用状態", value: <StatusMark kind="利用状態" status={detail.user_status} /> },
  ];
  if (detail.contact_no) facts.push({ label: "医療機関担当者番号", shownLabel: "担当者番号", value: formatCode(detail.contact_no), code: true });
  if (detail.user_type !== "社員") facts.push({ label: "多要素認証要否", shownLabel: "多要素認証要否", value: "はい" });
  if (detail.suspended_on) facts.push({ label: "停止日", shownLabel: "停止日", value: formatDate(detail.suspended_on) });
  if (detail.locked) {
    // 年は省く（解けるのは 15 分後）
    facts.push({ label: "ロックの状態", value: `ロック中（${formatDateTime(detail.locked_until).slice(5)} に解ける）` });
  }
  if (contact) {
    facts.push({ label: "医療機関", shownLabel: "医療機関", value: `${contact.institution_code ?? ""} ${contact.institution_name ?? ""}`.trim() });
  }
  return facts;
}

export function UserPane({ detail, form, onChange, roles, offices, showErrors, errors, suspendedOn, onSuspendedOn, today, actions }: UserPaneProps) {
  const isNew = detail === null;
  const staff = form.userType === "社員";

  const employeeNo = (
    <TextField
      label="社員番号"
      required={isNew}
      showErrors={showErrors}
      error={errors.employee_no || undefined}
      code
      maxLength={10}
      readOnly={!isNew}
      value={form.employeeNo}
      onChange={(value) => onChange({ employeeNo: value })}
    />
  );
  const invoiceRecipient = (
    <CheckField
      label="請求書受取"
      text={isNew ? "請求書を受け取る" : undefined}
      checked={form.invoiceRecipient && form.contactStatus !== "担当外"}
      disabled={form.contactStatus === "担当外"}
      onChange={(value) => onChange({ invoiceRecipient: value })}
    />
  );

  return (
    <>
      {detail && (
        <PaneGroup label="利用者の状態">
          <PaneFacts items={factsOf(detail)} />
        </PaneGroup>
      )}

      <PaneGroup label="利用者">
        {isNew && (
          <SelectField
            label="利用者区分"
            required
            value={form.userType}
            onChange={(v) => onChange({ userType: v as UserType, roles: [] })}
            options={choicesOf(USER_TYPES)}
          />
        )}
        <TextField
          label="ログイン ID"
          required
          showErrors={showErrors}
          error={errors.login_id || undefined}
          code
          maxLength={254}
          value={form.loginId}
          onChange={(loginId) => onChange({ loginId })}
        />
        {staff ? (
          <>
            {isNew ? (
              employeeNo
            ) : (
              <PanePair>
                {employeeNo}
                <SelectField
                  label="在籍状態"
                  options={choicesOf(["在籍", "退職"])}
                  value={form.employmentStatus}
                  onChange={(v) =>
                    onChange({ employmentStatus: v as UserForm["employmentStatus"], retiredOn: v === "在籍" ? "" : form.retiredOn })
                  }
                />
              </PanePair>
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
          </>
        ) : (
          <>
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
                shortPicker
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
            {isNew ? (
              invoiceRecipient
            ) : (
              <PanePair>
                <SelectField
                  label="担当状態"
                  options={choicesOf(["担当中", "担当外"])}
                  value={form.contactStatus}
                  onChange={(v) => onChange({ contactStatus: v as UserForm["contactStatus"] })}
                />
                {invoiceRecipient}
              </PanePair>
            )}
          </>
        )}
      </PaneGroup>

      <PaneGroup label="役割" action={actions.roles && <ActionButton action={actions.roles} />}>
        <MultiSelectField
          label="役割の選択"
          required
          showErrors={showErrors}
          error={errors.role_codes || undefined}
          options={roles.filter((r) => r.user_type === form.userType).map((r) => ({ value: r.role_code, label: r.role_name }))}
          values={form.roles}
          onChange={(next) => onChange({ roles: next })}
        />
      </PaneGroup>

      {detail && (
        <PaneGroup label="この利用者への操作">
          {(actions.temporary ?? actions.unlock ?? actions.resume) && (
            <PaneOperations>
              {actions.temporary && <ActionButton action={actions.temporary} />}
              {actions.unlock && <ActionButton action={actions.unlock} />}
              {actions.resume && <ActionButton action={actions.resume} />}
            </PaneOperations>
          )}
          {actions.suspend && (
            <PaneOperations>
              <DateField label="停止日" max={today} value={suspendedOn} onChange={onSuspendedOn} />
              <ActionButton action={actions.suspend} />
            </PaneOperations>
          )}
        </PaneGroup>
      )}
    </>
  );
}
