// 区分の値の並びと色の役割を決める 1 か所（PA-10）。画面はこの順で出し、色と記号を自分で決めない
import { SYMBOLS } from "./symbols";

export type StatusTone = "完了" | "注意" | "エラー" | "取り消し" | "操作";

/** 色の役割ごとの記号（symbols.ts の表）。「操作」は処理の途中 */
export const STATUS_SYMBOLS: Readonly<Record<StatusTone, string>> = SYMBOLS;

// 区分を足すとき: 原本（specs/design/{業務}/entities の enum）の順に { value, tone } の並びを書き、
// STATUS_TABLE に区分の名前で 1 行足す（StatusMark の kind と status の型がそのまま付く）。状態でない区分は tone を書かない

// 受注明細.状態（specs/design/sales/entities/EN-025.yaml の enum の順）
export const ORDER_LINE_STATUSES = [
  { value: "登録", tone: "操作" },
  { value: "保留", tone: "注意" },
  { value: "確定", tone: "完了" },
  { value: "出荷指示済", tone: "操作" },
  { value: "一部出荷", tone: "操作" },
  { value: "出荷確定", tone: "完了" },
  { value: "請求確定", tone: "完了" },
  { value: "返品確定", tone: "完了" },
  { value: "取り消し", tone: "取り消し" },
  { value: "打ち切り", tone: "取り消し" },
] as const satisfies readonly { value: string; tone: StatusTone }[];

// 消費報告明細.読取方法（specs/design/sales/entities/EN-036.yaml の enum の順）
export const CAPTURE_METHODS = ["バーコード", "手入力"] as const;

// 利用者.利用状態（specs/design/sales/entities/EN-004.yaml の enum の順）
export const USER_STATUSES = [
  { value: "利用中", tone: "完了" },
  { value: "停止", tone: "取り消し" },
] as const satisfies readonly { value: string; tone: StatusTone }[];

// 利用者.利用者区分のうち、画面で選ぶ値（specs/design/sales/entities/EN-004.yaml。バッチは選べない。DC-189）
export const USER_TYPES = ["社員", "医療機関担当者"] as const;

// 操作記録.結果（specs/design/sales/entities/EN-007.yaml の enum の順）
export const OPERATION_RESULTS = [
  { value: "成功", tone: "完了" },
  { value: "拒否", tone: "エラー" },
] as const satisfies readonly { value: string; tone: StatusTone }[];

// 医療機関.取引状態（EN-008）の enum の順
export const TRADE_STATUSES = [
  { value: "取引中", tone: "完了" },
  { value: "取引停止", tone: "取り消し" },
] as const satisfies readonly { value: string; tone: StatusTone }[];

// 商品.販売状態（specs/design/sales/entities の enum の順）
export const SALES_STATUSES = [
  { value: "販売中", tone: "完了" },
  { value: "販売終了", tone: "取り消し" },
] as const satisfies readonly { value: string; tone: StatusTone }[];

// 契約単価.承認状態（specs/design/sales/entities の enum の順）
export const APPROVAL_STATUSES = [
  { value: "入力", tone: "注意" },
  { value: "承認", tone: "完了" },
  { value: "差し戻し", tone: "エラー" },
] as const satisfies readonly { value: string; tone: StatusTone }[];

// 販売許可の有効期限に添える言葉（SC-21・SC-06）
export const LICENSE_EXPIRIES = [
  { value: "期限が近い", tone: "注意" },
  { value: "期限切れ", tone: "エラー" },
] as const satisfies readonly { value: string; tone: StatusTone }[];

export const STATUS_TABLE = {
  取引状態: TRADE_STATUSES,
  販売状態: SALES_STATUSES,
  承認状態: APPROVAL_STATUSES,
  販売許可の期限: LICENSE_EXPIRIES,
  受注明細: ORDER_LINE_STATUSES,
  利用状態: USER_STATUSES,
  操作結果: OPERATION_RESULTS,
  読取方法: CAPTURE_METHODS.map((value) => ({ value })),
} as const satisfies Readonly<Record<string, readonly { value: string; tone?: StatusTone }[]>>;

export type StatusKind = keyof typeof STATUS_TABLE;
export type StatusValue<K extends StatusKind> = (typeof STATUS_TABLE)[K][number]["value"];

export type OrderLineStatus = StatusValue<"受注明細">;
export type CaptureMethod = (typeof CAPTURE_METHODS)[number];

/** 文字列（API の値など）を区分の値に絞る。区分に無ければ undefined */
export function statusValue<K extends StatusKind>(kind: K, value: string): StatusValue<K> | undefined {
  const entries: readonly { value: StatusValue<StatusKind> }[] = STATUS_TABLE[kind];
  return entries.find((entry) => entry.value === value)?.value as StatusValue<K> | undefined;
}

export function statusTone(kind: StatusKind, value: string): StatusTone | undefined {
  const entries: readonly { value: string; tone?: StatusTone }[] = STATUS_TABLE[kind];
  return entries.find((entry) => entry.value === value)?.tone;
}
