// PA-23 メッセージの窓の決まり（MD-31）。描かない。窓の部品は parts/Message.tsx
export type WindowKind = "完了" | "エラー" | "注意" | "確認";
export type WindowButton = "閉じる" | "いいえ" | "はい";

export interface WindowView {
  heading: string;
  role: "dialog" | "alertdialog";
  buttons: readonly WindowButton[];
  /** 開いたときに選んでおくボタン */
  focus: WindowButton;
}

export interface WindowKey {
  key: string;
  /** 押したまま続けて届いたキー */
  repeat?: boolean;
}

const HEADINGS: Readonly<Record<WindowKind, string>> = {
  完了: "● 完了",
  エラー: "✕ エラー",
  注意: "▲ 注意",
  確認: "？ 確認",
};

const LISTED = 5;

export function view(kind: WindowKind): WindowView {
  const asking = kind === "確認";
  return {
    heading: HEADINGS[kind],
    role: kind === "完了" ? "dialog" : "alertdialog",
    buttons: asking ? ["いいえ", "はい"] : ["閉じる"],
    focus: asking ? "いいえ" : "閉じる",
  };
}

/** answer が null の間は開いたまま。focus は次に選ぶボタン */
export function press(
  { kind, focus }: { kind: WindowKind; focus: WindowButton },
  { key, repeat = false }: WindowKey,
): { answer: WindowButton | null; focus: WindowButton } {
  const asking = kind === "確認";
  // 前の窓や画面から押したままのキーでは決めない
  if ((key === "Enter" || key === "Escape") && !repeat) {
    return { answer: !asking ? "閉じる" : key === "Enter" ? focus : "いいえ", focus };
  }
  if (!asking) return { answer: null, focus };
  if (key === "ArrowRight") return { answer: null, focus: "はい" };
  if (key === "ArrowLeft") return { answer: null, focus: "いいえ" };
  if (key === "Tab") return { answer: null, focus: focus === "はい" ? "いいえ" : "はい" };
  return { answer: null, focus };
}

/** 直す所。5 件まで並べ、残りは数で出す */
export function error_items(names: readonly string[]): { items: readonly string[]; more: string | null } {
  const rest = names.length - LISTED;
  return { items: names.slice(0, LISTED), more: rest > 0 ? `ほか ${rest} 件` : null };
}
