// 区画のタブの決まり（MD-31。PA-22・PA-27）。画面に描かずに確かめられる形にする

const BASIC = "基本";
const EDI = "Web 注文と EDI";
const BILLING = "請求の設定";
const CREDIT = "与信限度";
const LICENSE = "販売許可";
const CONSENT = "90 日未満の了承";
const DESTINATION = "納品先";
const CALENDAR = "営業日カレンダー";
const CENTER = "センター稼働日";
const PRODUCT = "商品";
const PRICE = "標準単価の履歴";

/** 画面ごとのタブの順と、直せる役割（SC-06・SC-35） */
const TABS: Readonly<Record<string, readonly (readonly [string, readonly string[]])[]>> = {
  "SC-06": [
    [BASIC, ["SALES_ADMIN"]],
    [EDI, ["SALES_ADMIN", "IT_ADMIN"]],
    [BILLING, ["ACCOUNTING"]],
    [CREDIT, ["ACCOUNTING"]],
    [LICENSE, ["QA_REGULATORY"]],
    [CONSENT, ["SALES_ADMIN"]],
    [DESTINATION, ["SALES_ADMIN"]],
  ],
  "SC-35": [
    [CALENDAR, ["IT_ADMIN"]],
    [CENTER, ["LOGISTICS"]],
  ],
};

/** 操作（ボタンの名前）が保存するタブ */
const SAVES: Readonly<Record<string, readonly string[]>> = {
  医療機関を登録: [BASIC, EDI, BILLING],
  医療機関を変更: [BASIC, EDI],
  請求の設定を変更: [BILLING],
  与信限度を設定: [CREDIT],
  販売許可を登録: [LICENSE],
  販売許可を変更: [LICENSE],
  了承を登録: [CONSENT],
  納品先を足す: [DESTINATION],
  納品先を変更: [DESTINATION],
  商品を登録: [PRODUCT],
  商品を変更: [PRODUCT],
  標準単価を足す: [PRICE],
  営業日カレンダーを保存: [CALENDAR],
  センター稼働日を保存: [CENTER],
};

/** 直せる区画のうちタブの順で最初。直せる区画が無ければ最初のタブ */
export function first({ screen, roles }: { screen: string; roles: readonly string[] }): string {
  const tabs = TABS[screen];
  return (tabs.find(([, editors]) => editors.some((role) => roles.includes(role))) ?? tabs[0])[0];
}

/** タブの印。誤りがあるときは誤りだけを出す */
export function marks({ input, errors }: { input: boolean; errors: number }) {
  if (errors > 0) return { mark: "✕", count: errors, read: `誤り ${errors} 件` };
  return input ? { mark: "入力中", count: null, read: "入力中" } : { mark: null, count: null, read: null };
}

export type TabOperation = "back" | "row" | "switch" | "show";

/** 捨ててよいかを聞くか。back は画面を戻る、row はそのタブの行を選ぶ・新しく入れる、show は表を出し直す */
export function discard({
  dirty,
  operation,
  tab,
}: {
  dirty: readonly string[];
  operation: TabOperation;
  tab?: string | null;
}) {
  const lost = operation === "switch" ? [] : operation === "row" ? dirty.filter((name) => name === tab) : [...dirty];
  const message = lost.length === 0 ? null : operation === "back" ? "MSG-C12" : "MSG-C25";
  return { message, targets: lost };
}

/** 保存した（読み直した）後に、最新に替えるタブと、入力の印が残るタブ */
export function saved({
  dirty,
  action,
  result,
}: {
  dirty: readonly string[];
  action: string;
  result: "ok" | "reload" | "failed";
}) {
  const refresh = result === "failed" ? [] : [...(SAVES[action] ?? [])];
  return { refresh, dirty: dirty.filter((name) => !refresh.includes(name)) };
}

/** 押した操作が保存するタブの誤りだけを残す */
export function errors({ errors: found, action }: { errors: Readonly<Record<string, number>>; action: string }) {
  const own = SAVES[action] ?? [];
  return Object.fromEntries(Object.entries(found).filter(([tab]) => own.includes(tab)));
}

/** 左右の矢印で移る先。押せないタブは飛ばし、端の先へは動かない */
export function move({
  tabs,
  disabled,
  current,
  key,
}: {
  tabs: readonly string[];
  disabled: readonly string[];
  current: string;
  key: string;
}): string {
  const step = key === "ArrowRight" ? 1 : key === "ArrowLeft" ? -1 : 0;
  if (step === 0) return current;
  for (let i = tabs.indexOf(current) + step; i >= 0 && i < tabs.length; i += step) {
    if (!disabled.includes(tabs[i])) return tabs[i];
  }
  return current;
}
