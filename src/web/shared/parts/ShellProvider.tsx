// PA-14 の土台。利用者・メニュー・仮のパスワードの制限・期限切れ・メニューの開閉を、画面より上で 1 回だけ持つ。
// 画面と型はここから読む。仮のパスワードの制限が効くのは AppShell を通る画面だけで、守るのは API
import { createContext, Fragment, useContext, useState, type ReactNode } from "react";
import { claimRetainedState, clearRetainedState } from "./retained";

export interface MenuGroup {
  label: string;
  /**
   * allowed は見え方だけ。権限は API が確かめる。
   * end は、行き先ちょうどの頁だけを「今の画面」にする（省くと下の階層でも今の画面）
   */
  items: readonly { to: string; label: string; allowed?: boolean; end?: boolean }[];
}

export interface ShellUser {
  /** 利用者の識別。変わると前の利用者の検索条件と画面の状態を捨てる */
  id: string;
  name: string;
  role: string;
  /** 仮のパスワードの間は true。パスワード変更とヘルプ・問合せ窓口だけを開く */
  mustChangePassword: boolean;
}

export interface ShellSettings {
  /** ログインの前は null */
  user: ShellUser | null;
  passwordChangeTo: string;
  loginTo: string;
  menu?: readonly MenuGroup[];
  /** 見出しの右の知らせ */
  notices?: ReactNode;
  /** ヘルプ・問合せ窓口の行き先 */
  helpTo?: string;
  /** いま開いている画面の番号。ヘルプを開くときに渡す */
  screenId?: string;
  /** 問合せ窓口の入口を出さない（ログインしていないと開けないとき） */
  helpHidden?: boolean;
  /** ログインの期限切れ（UNAUTHENTICATED）を受けたら true */
  sessionExpired?: boolean;
}

export interface Shell extends ShellSettings {
  helpTo: string;
  /** 使える項目だけの区切り（項目の無い区切りは出さない） */
  menu: readonly MenuGroup[];
  menuOpen: boolean;
  setMenuOpen: (open: boolean) => void;
}

const ShellContext = createContext<Shell | null>(null);

export const NARROW = "(max-width: 720px)";

export function ShellProvider({
  children,
  menu = [],
  helpTo = "/help",
  ...settings
}: ShellSettings & { children: ReactNode }) {
  const [menuOpen, setMenuOpen] = useState(() => !window.matchMedia(NARROW).matches);
  // 利用者の交代・ログアウト・期限切れでは、前の人の条件を捨てる（最初の表示では捨てない）。
  // 子を描く前に消すので描画の中で行い、交代のときは子を作り直して画面の中の状態も残さない
  const userId = settings.user?.id ?? null;
  const expired = settings.sessionExpired === true;
  // 付け直したときも、前の持ち主と違えば子を描く前に捨てる
  const [seen, setSeen] = useState(() => {
    claimRetainedState(userId);
    return { userId, expired, generation: 0 };
  });
  if (seen.userId !== userId || seen.expired !== expired) {
    const replaced = seen.userId !== null && seen.userId !== userId;
    if (seen.userId !== userId) claimRetainedState(userId);
    if (expired && !seen.expired) clearRetainedState();
    setSeen({ userId, expired, generation: seen.generation + (replaced ? 1 : 0) });
  }
  const groups = menu
    .map((group) => ({ ...group, items: group.items.filter((item) => item.allowed !== false) }))
    .filter((group) => group.items.length > 0);
  return (
    <ShellContext.Provider value={{ ...settings, menu: groups, helpTo, menuOpen, setMenuOpen }}>
      <Fragment key={seen.generation}>{children}</Fragment>
    </ShellContext.Provider>
  );
}

export function useShell(): Shell {
  const shell = useContext(ShellContext);
  // 利用者を読めないまま画面の枠を出さない
  if (!shell) throw new Error("ShellProvider の外では画面の枠を出せない");
  return shell;
}
