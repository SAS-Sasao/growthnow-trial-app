// 役割ごとに出すタブと直せる区画（SC-06・21・29 と openapi.yaml の x-roles）。権限の確認は API が行う
export const SALES = "SALES";
export const SALES_ADMIN = "SALES_ADMIN";
export const LOGISTICS = "LOGISTICS";
export const ACCOUNTING = "ACCOUNTING";
export const QA = "QA_REGULATORY";
export const IT_ADMIN = "IT_ADMIN";
export const PRODUCT = "PRODUCT";
export const BRANCH_MANAGER = "BRANCH_MANAGER";

export const hasRole = (roles: readonly string[], ...wanted: string[]): boolean =>
  wanted.some((role) => roles.includes(role));
