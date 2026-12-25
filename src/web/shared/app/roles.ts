// 役割コードと役割名。役割は 15 個に固定で（EN-005）、/me は役割コードだけを返すので、名前は画面が持つ
const ROLE_NAMES: Readonly<Record<string, string>> = {
  SALES: "営業",
  SALES_ADMIN: "営業事務",
  LOGISTICS: "物流",
  ACCOUNTING: "経理",
  QA_REGULATORY: "品質保証・薬事",
  IT_ADMIN: "情報システム",
  ACCOUNTING_MANAGER: "経理課長",
  PRODUCT: "商品",
  CONSIGNMENT_SALES: "預託営業",
  INVOICE_MAILING: "請求書郵送",
  BRANCH_MANAGER: "営業所長",
  INTERNAL_AUDIT: "内部監査",
  HOSPITAL_ORDER: "医療機関注文",
  HOSPITAL_CONSUMPTION: "医療機関消費報告",
  HOSPITAL_INVOICE: "医療機関請求書受取",
};

export const roleNames = (codes: readonly string[]): string => codes.map((code) => ROLE_NAMES[code] ?? code).join("・");
