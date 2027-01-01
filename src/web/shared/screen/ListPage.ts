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
