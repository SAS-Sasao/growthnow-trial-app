// PA-24 メニューの行と PA-25 よく使う機能。並び・準備中・矢印の移り先は screen/MenuRows が決める
import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useSyncExternalStore,
  type KeyboardEvent,
  type ReactNode,
} from "react";
import { Link, useNavigate } from "react-router";
import { screenOf, screenPath } from "../app/paths";
import * as MenuRows from "../screen/MenuRows";
import { useShell } from "./ShellProvider";
import styles from "./MenuEntries.module.css";

const SLIP = <path d="M6 3h12v18l-2-1.5-2 1.5-2-1.5-2 1.5-2-1.5L6 21zM9 7.5l3 4 3-4M12 11.5v5M9.5 12.5h5M9.5 15h5" />;
const BOX = <path d="M3.5 8 12 3.5 20.5 8v8.5L12 21l-8.5-4.5zM3.5 8 12 12.5 20.5 8M12 12.5V21" />;
/** 分類のアイコン（画面一覧の「メニューの分類のアイコン」）。飾りなので読み上げない */
const ICONS: Readonly<Record<string, ReactNode>> = {
  受注: (
    <>
      <rect x="5" y="4" width="14" height="17" rx="1" />
      <path d="M9 2.8h6v3H9zM8.5 11h7M8.5 15h7" />
    </>
  ),
  在庫と回収: BOX,
  請求: SLIP,
  帳票とマスタ: (
    <>
      <rect x="3.5" y="4.5" width="17" height="15" rx="1" />
      <path d="M3.5 9.5h17M9.5 9.5v10M3.5 14.5h17" />
    </>
  ),
  管理: (
    <>
      <path d="M4 7h9M17 7h3M4 17h3M11 17h9" />
      <circle cx="15" cy="7" r="2" />
      <circle cx="9" cy="17" r="2" />
    </>
  ),
  本人: (
    <>
      <circle cx="12" cy="8" r="4" />
      <path d="M4.5 20.5c.8-4 3.6-6 7.5-6s6.7 2 7.5 6" />
    </>
  ),
  注文: (
    <>
      <path d="M3 4h2.5l2.2 11h10l2-7.5H6.5" />
      <circle cx="9.5" cy="19" r="1.4" />
      <circle cx="16.5" cy="19" r="1.4" />
    </>
  ),
  預託在庫: BOX,
  請求書: SLIP,
};

export interface MenuData {
  menu: readonly MenuRows.MenuGroup[];
  /** 役割で使える画面 */
  screens: readonly string[];
  /** 画面の側の登録の一覧 */
  built: readonly string[];
  roles: readonly string[];
}

/** メニューの画面が渡す。部品の見本の画面には無いので、そのときは土台のメニューから作る */
export const MenuContext = createContext<MenuData | null>(null);

function useMenuData(): MenuData {
  const given = useContext(MenuContext);
  const { menu } = useShell();
  if (given) return given;
  const groups = menu.map((group) => ({
    label: group.label,
    items: group.items.map((item) => ({ screenId: screenOf(item.to, "internal") ?? item.to, label: item.label })),
  }));
  const screens = groups.flatMap((group) => group.items.map((item) => item.screenId));
  return { menu: groups, screens, built: screens, roles: [] };
}

const NARROW = "(max-width: 720px)";

function useNarrow(): boolean {
  return useSyncExternalStore(
    (changed) => {
      const query = window.matchMedia(NARROW);
      query.addEventListener("change", changed);
      return () => query.removeEventListener("change", changed);
    },
    () => window.matchMedia(NARROW).matches,
  );
}

/** 分類の行と、その右のよく使う機能。携帯の幅では、よく使う機能を先に置く（Tab の順を見た目に合わせる） */
export function MenuEntries() {
  const data = useMenuData();
  const narrow = useNarrow();
  const lines = <MenuLines key="lines" {...data} />;
  const favorites = <Favorites key="favorites" {...data} />;
  return <div className={styles.layout}>{narrow ? [favorites, lines] : [lines, favorites]}</div>;
}

function MenuLines({ menu, screens, built }: MenuData) {
  const navigate = useNavigate();
  const { rows } = MenuRows.build({ menu, screens, built });
  const buttons = useRef<(HTMLButtonElement | null)[][]>([]);

  // 開いたとき最初のボタンを選んでおく（PA-24）
  useEffect(() => {
    buttons.current[0]?.[0]?.focus();
  }, []);

  // 折り返した行は、前の分類のまとまりに入れる
  const groups: { label: string; lines: { row: number; buttons: MenuRows.MenuButton[] }[] }[] = [];
  rows.forEach((row, index) => {
    if (row.label) groups.push({ label: row.label, lines: [] });
    groups[groups.length - 1].lines.push({ row: index, buttons: row.buttons });
  });

  const move = (event: KeyboardEvent, row: number, col: number) => {
    if (!event.key.startsWith("Arrow") || event.altKey || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    const to = MenuRows.move(
      rows.map((r) => r.buttons.length),
      { row, col },
      event.key,
      window.innerWidth,
    );
    buttons.current[to.row]?.[to.col]?.focus();
  };

  return (
    <div className={styles.frame}>
      {groups.map((group) => (
        <div key={group.label} role="group" aria-label={group.label} className={styles.group}>
          <div className={styles.category}>
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              {ICONS[group.label]}
            </svg>
            <span>{group.label}</span>
          </div>
          <div className={styles.lines}>
            {group.lines.map((line) => (
              <div key={line.row} className={styles.line}>
                {line.buttons.map((button, col) => (
                  <button
                    key={button.screen}
                    type="button"
                    ref={(element) => {
                      (buttons.current[line.row] ??= [])[col] = element;
                    }}
                    // 準備中は矢印で選べるように disabled にしない（押せないことは読み上げに伝える）
                    aria-disabled={button.ready ? undefined : true}
                    onKeyDown={(event) => move(event, line.row, col)}
                    onClick={() => {
                      const to = MenuRows.press(button, "Enter");
                      if (to) navigate(screenPath(to));
                    }}
                  >
                    {button.label}
                    {!button.ready && <small>準備中</small>}
                  </button>
                ))}
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

function Favorites({ roles, menu, screens, built }: MenuData) {
  const { items, shown } = MenuRows.favorites({ roles, menu, screens, built });
  if (!shown) return null;
  return (
    <section aria-labelledby="favorites-heading" className={styles.favorites}>
      <h2 id="favorites-heading">よく使う機能</h2>
      <ul>
        {items.map((item) => (
          <li key={item.screen}>
            <span aria-hidden="true">★</span>
            <Link to={screenPath(item.screen)}>{item.label}</Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
