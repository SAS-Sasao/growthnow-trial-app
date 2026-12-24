// マスタの API の応答の形（specs/design/sales/openapi.yaml の API-038・039・048・049・052・057・062）
export type InstitutionType = "病院" | "診療所" | "調剤薬局";
export type ClosingDayType = "月末" | "20日" | "25日";
export type TradeStatus = "取引中" | "取引停止";
export type BillingType = "医療機関ごと" | "法人一括";
export type SalesStatus = "販売中" | "販売終了";
export type ApprovalStatus = "入力" | "承認" | "差し戻し";
export type DestinationStatus = "利用中" | "停止";
export type ConsentStatus = "了承" | "取り下げ";

export const INSTITUTION_TYPES: readonly InstitutionType[] = ["病院", "診療所", "調剤薬局"];
export const CLOSING_DAY_TYPES: readonly ClosingDayType[] = ["月末", "20日", "25日"];
export const BILLING_TYPES: readonly BillingType[] = ["医療機関ごと", "法人一括"];

export interface CodeItem {
  code: string;
  name: string;
  user_id?: string;
  active?: boolean;
}

export interface InstitutionListRow {
  institution_code: string;
  institution_name: string;
  institution_type?: InstitutionType;
  office_code?: string;
  sales_rep_no?: string;
  closing_day_type?: ClosingDayType;
  trade_status?: TradeStatus;
  nearest_license_valid_to?: string | null;
}

export interface Destination {
  destination_code: string;
  destination_name: string;
  postal_code?: string | null;
  address: string;
  phone_no?: string | null;
  center_code: string;
  destination_status: DestinationStatus;
  hospital_department_code?: string | null;
  version: number;
}

export interface License {
  license_type_code: string;
  valid_from: string;
  valid_to: string;
  license_no: string;
  verified_on: string;
  verified_by?: string;
  version: number;
}

export interface CreditLimit {
  credit_limit?: number | null;
  set_on?: string | null;
  set_by?: string | null;
  version?: number | null;
  shared?: boolean;
  member_institution_count?: number;
}

export interface Consent {
  consent_status?: ConsentStatus | null;
  consented_on?: string | null;
  consenter_title?: string | null;
  version?: number | null;
}

export interface InstitutionDetail {
  institution_code: string;
  institution_name: string;
  institution_name_kana?: string | null;
  institution_type: InstitutionType;
  billing_code: string;
  office_code: string;
  sales_rep_no?: string | null;
  closing_day_type: ClosingDayType;
  invoice_mail_required: boolean;
  lot_on_invoice: boolean;
  consignment_enabled: boolean;
  web_order_enabled: boolean;
  edi_enabled: boolean;
  edi_partner_code?: string | null;
  postal_code?: string | null;
  address?: string | null;
  phone_no?: string | null;
  trade_status: TradeStatus;
  trade_stopped_on?: string | null;
  version: number;
  destinations?: Destination[];
  licenses?: License[];
  credit_limit?: CreditLimit | null;
  short_expiry_consent?: Consent | null;
}

export interface BillingListRow {
  billing_code: string;
  billing_name: string;
  billing_type: BillingType;
  closing_day_type?: ClosingDayType | null;
  payer_name_kana?: string | null;
}

export interface LinkedInstitution {
  institution_code: string;
  institution_name: string;
  closing_day_type?: ClosingDayType;
}

export interface BillingDetail extends BillingListRow {
  attention?: string | null;
  postal_code: string;
  address: string;
  phone_no?: string | null;
  invoice_email?: string | null;
  version: number;
  institutions?: LinkedInstitution[];
}

export interface ProductRow {
  product_code: string;
  product_name: string;
  specification?: string | null;
  maker_name?: string | null;
  class_code?: string;
  gtin?: string | null;
  sales_unit?: string;
  units_per_sales_unit?: number;
  sales_status?: SalesStatus;
  standard_price?: number | string | null;
}

export interface ContractPriceRow {
  institution_code: string;
  institution_name?: string;
  product_code: string;
  product_name?: string;
  valid_from: string;
  valid_to?: string | null;
  contract_price: number | string;
  approval_status: ApprovalStatus;
  entered_by?: string | null;
  approved_by?: string | null;
  reject_reason?: string | null;
}
