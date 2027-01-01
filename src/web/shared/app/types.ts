// API の要求と応答の型（specs/design/sales/openapi.yaml の該当の口から起こした）
export type UserType = "社員" | "医療機関担当者";
export type UserStatus = "利用中" | "停止";
export type OperationType = "登録" | "変更" | "取り消し" | "出力" | "参照" | "ログイン" | "ログアウト";
export type OperationResult = "成功" | "拒否";

export interface Problem {
  code?: string;
  errors?: { field?: string; message?: string }[];
}

/** API-080・084 */
export interface Me {
  user_id: string;
  display_name: string;
  user_type: UserType;
  institution_code?: string;
  institution_name?: string;
  password_change_required?: boolean;
  roles: string[];
  screens: string[];
  session_expires_at?: string;
}

/** API-113 */
export interface LocalLoginResult {
  redirect_to: string;
}

/** API-085。役割で見ない件数の項目は省かれる */
export interface MenuNotices {
  expiring_licenses?: number;
  import_errors?: number;
  overdue_holds?: number;
  pending_holds?: number;
  send_errors?: number;
  short_expiry_consignments?: number;
}

export interface Page<T> {
  items: T[];
  page: number;
  size: number;
  total: number;
}

/** API-086 */
export interface UserRow {
  user_id: string;
  user_type: UserType;
  display_name: string;
  login_id: string;
  roles: string[];
  user_status: UserStatus;
  locked: boolean;
  last_login_at?: string;
}

/** API-087 */
export interface UserDetail {
  user_id: string;
  user_type: UserType;
  login_id: string;
  version: number;
  user_status: UserStatus;
  employee_no?: string;
  contact_no?: string;
  employee?: {
    employee_name?: string;
    office_code?: string;
    email?: string;
    employment_status?: "在籍" | "退職";
    retired_on?: string;
  };
  contact?: {
    institution_code?: string;
    institution_name?: string;
    contact_name?: string;
    department_name?: string;
    email?: string;
    invoice_recipient?: boolean;
    contact_status?: "担当中" | "担当外";
  };
  roles: { role_code: string; role_name?: string; granted_on?: string }[];
  locked?: boolean;
  locked_until?: string | null;
  mfa_required?: boolean;
  password_managed?: boolean;
  suspended_on?: string;
  last_login_at?: string;
}

/** API-093 */
export interface RoleRow {
  role_code: string;
  role_name: string;
  role_description?: string;
  user_type: UserType;
}

/** API-088 */
export interface CreatedUser {
  user_id: string;
  contact_no?: string;
  version: number;
}

/** API-094 */
export interface OperationLog {
  log_no: number;
  operated_at: string;
  user_id?: string;
  /** 登録の無いログイン ID の操作では、利用者 ID と一緒に項目ごと無い */
  display_name?: string;
  login_id?: string;
  login_id_input?: string;
  operation_type: OperationType;
  result: OperationResult;
  function_id?: string;
  target_table?: string;
  target_key?: string;
  operation_detail?: string;
  client_address?: string;
}

/** API-112 */
export interface Help {
  contact: { phone_no: string; email: string; hours: string };
  screens: { screen_id: string; screen_name: string; usage: string }[];
}

/** API-038（社員の利用者の画面で医療機関を引く分） */
export interface InstitutionRow {
  institution_code: string;
  institution_name: string;
  institution_type?: string;
  office_code?: string;
  trade_status?: string;
}

/** API-062 */
export interface CodeList {
  items: { code: string; name: string; active?: boolean }[];
}
