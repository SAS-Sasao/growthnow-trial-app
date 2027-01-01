// PA-23 重なった知らせの並び（MD-31）。窓は同時に 1 つだけ出す
export interface Queued {
  kind: "完了" | "エラー" | "注意" | "確認";
  /** メッセージの番号。無ければ文で見分ける */
  id?: string;
  text?: string;
  target?: string | null;
}

/** ログインの期限切れ。ほかの知らせは捨てる */
const EXPIRED = "MSG-C06";
const ORDER = ["エラー", "注意", "確認", "完了"] as const;

const same = (a: Queued, b: Queued) =>
  a.kind === b.kind && (a.id ?? a.text) === (b.id ?? b.text) && (a.target ?? null) === (b.target ?? null);

export function push<T extends Queued>(waiting: readonly T[], note: T): readonly T[] {
  return waiting.some((w) => same(w, note)) ? waiting : [...waiting, note];
}

export function next<T extends Queued>(waiting: readonly T[]): { message: T | null; rest: readonly T[] } {
  const expired = waiting.find((w) => w.id === EXPIRED);
  if (expired) return { message: expired, rest: [] };
  for (const kind of ORDER) {
    const message = waiting.find((w) => w.kind === kind);
    if (message) return { message, rest: waiting.filter((w) => w !== message) };
  }
  return { message: null, rest: [] };
}
