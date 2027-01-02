// PA-02 一覧の件数（MD-31）。区画の高さから、1 ページに入る件数を決める。値は ui-parts.yaml の PA-02 の決まり
const HEAD = 30;
const PAGER = 36;
const ROW = 28;
const LEAST = 5;
const MOST = 100;

export function size(height: number): number {
  return Math.min(MOST, Math.max(LEAST, Math.floor((height - HEAD - PAGER) / ROW)));
}

/** 件数が変わった後に、今の 1 行目（1 から数える）が入るページ */
export function page_for(first: number, pageSize: number, total: number): number {
  const last = Math.max(1, Math.ceil(total / pageSize));
  return Math.min(last, Math.max(1, Math.ceil(first / pageSize)));
}

/** マスタ一覧のタブごとの、行を開く先の画面を使える役割 */
const OPENERS: Readonly<Record<string, readonly string[]>> = {
  医療機関: ["SALES", "SALES_ADMIN", "ACCOUNTING", "QA_REGULATORY", "IT_ADMIN", "BRANCH_MANAGER"],
  請求先: ["ACCOUNTING"],
  商品: ["PRODUCT"],
  契約単価: ["SALES", "SALES_ADMIN", "BRANCH_MANAGER"],
};

/** 行を開けるかと、帯に出す一覧の使い方の文。開けない役割には文も出さない */
export function openable({ tab, roles }: { tab: string; roles: readonly string[] }): {
  open: boolean;
  tip: string | null;
} {
  const open = (OPENERS[tab] ?? []).some((role) => roles.includes(role));
  return { open, tip: open ? "行を選んで Enter で開く" : null };
}
