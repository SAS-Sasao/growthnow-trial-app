// メニューの行とよく使う機能の決まり（MD-31。PA-24・25・SC-14・SC-15）。画面に描かずに確かめられる形にする

export interface MenuGroup {
  label: string;
  items: readonly { screenId: string; label: string }[];
}

export interface MenuButton {
  screen: string;
  label: string;
  /** false は準備中（画面の側の登録の一覧に無い） */
  ready: boolean;
}

export interface MenuPosition {
  row: number;
  col: number;
}

const PER_ROW = 4;
const NARROW_WIDTH = 720;
const FAVORITE_LIMIT = 6;
/** パスワード変更とヘルプは社内向けと医療機関向けで共通の画面なので、いつも使える（PA-24） */
const ALWAYS_READY: readonly string[] = ["SC-32", "SC-34"];

/** 役割ごとのよく使う機能。役割の順もこの順（画面一覧の「よく使う機能」。仮置き INQ-209） */
const FAVORITES: readonly (readonly [string, readonly string[]])[] = [
  ["SALES", ["SC-16", "SC-03", "SC-21", "SC-19"]],
  ["SALES_ADMIN", ["SC-01", "SC-16", "SC-03", "SC-10"]],
  ["LOGISTICS", ["SC-03", "SC-16", "SC-10"]],
  ["ACCOUNTING", ["SC-12", "SC-20", "SC-10"]],
  ["QA_REGULATORY", ["SC-05", "SC-21"]],
  ["IT_ADMIN", ["SC-22", "SC-23", "SC-30"]],
  ["ACCOUNTING_MANAGER", ["SC-09"]],
  ["PRODUCT", ["SC-21"]],
  ["CONSIGNMENT_SALES", ["SC-19", "SC-26"]],
  ["INVOICE_MAILING", ["SC-20"]],
  ["BRANCH_MANAGER", ["SC-16", "SC-03", "SC-19", "SC-21"]],
  ["INTERNAL_AUDIT", ["SC-23"]],
  ["HOSPITAL_ORDER", ["SC-02", "SC-18"]],
  ["HOSPITAL_CONSUMPTION", ["SC-04"]],
  ["HOSPITAL_INVOICE", ["SC-13"]],
];

const isReady = (screen: string, built: readonly string[]) => ALWAYS_READY.includes(screen) || built.includes(screen);

interface MenuSource {
  menu: readonly MenuGroup[];
  screens: readonly string[];
  built: readonly string[];
}

/** 分類の行。5 つ目からは分類の名前の無い次の行に分ける */
export function build({ menu, screens, built }: MenuSource) {
  const rows = menu.flatMap((group) => {
    const buttons: MenuButton[] = group.items
      .filter((item) => screens.includes(item.screenId))
      .map((item) => ({ screen: item.screenId, label: item.label, ready: isReady(item.screenId, built) }));
    return Array.from({ length: Math.ceil(buttons.length / PER_ROW) }, (_, n) => ({
      label: n === 0 ? group.label : "",
      buttons: buttons.slice(n * PER_ROW, (n + 1) * PER_ROW),
    }));
  });
  return { rows, first: rows.length > 0 ? { row: 0, col: 0 } : null };
}

/** 矢印のキーで移る先。rows は行ごとのボタンの数。720px 以下は 1 列 */
export function move(rows: readonly number[], at: MenuPosition, key: string, width = 1366): MenuPosition {
  const back = key === "ArrowLeft" || key === "ArrowUp";
  if (!back && key !== "ArrowRight" && key !== "ArrowDown") return at;
  if (width > NARROW_WIDTH && (key === "ArrowUp" || key === "ArrowDown")) {
    const row = at.row + (back ? -1 : 1);
    if (row < 0 || row >= rows.length) return at;
    return { row, col: Math.min(at.col, rows[row] - 1) };
  }
  const order = rows.flatMap((count, row) => Array.from({ length: count }, (_, col) => ({ row, col })));
  const index = order.findIndex((p) => p.row === at.row && p.col === at.col);
  return order[index + (back ? -1 : 1)] ?? at;
}

/** Enter で進む先。準備中は進まない */
export function press(button: MenuButton, key: string): string | null {
  return key === "Enter" && button.ready ? button.screen : null;
}

export function favorites({ roles, menu, screens, built }: MenuSource & { roles: readonly string[] }) {
  const labels = new Map(menu.flatMap((group) => group.items.map((item) => [item.screenId, item.label] as const)));
  const wanted = FAVORITES.filter(([role]) => roles.includes(role)).flatMap(([, list]) => list);
  const items = [...new Set(wanted)]
    .filter((screen) => labels.has(screen) && screens.includes(screen) && isReady(screen, built))
    .slice(0, FAVORITE_LIMIT)
    .map((screen) => ({ screen, label: labels.get(screen)! }));
  return { items, shown: items.length > 0 };
}

/** 知らせ。0 件は出さない。行き先が準備中なら押せない */
export function notices({
  notices: list,
  built,
}: {
  notices: readonly { screen: string; count: number }[];
  built: readonly string[];
}) {
  return list.filter((n) => n.count > 0).map(({ screen, count }) => ({ screen, count, ready: isReady(screen, built) }));
}
