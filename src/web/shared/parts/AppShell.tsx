// PA-14 見出しとメニュー。番号の欄は見出しの左上に罫線で区切って置く。利用者とメニューは ShellProvider から読む
import { useEffect, useId, type ReactNode } from "react";
import { Link, Navigate, NavLink, useLocation } from "react-router";
import { messageForCode } from "../messages";
import { Message } from "./Message";
import { useShell } from "./ShellProvider";
import styles from "./AppShell.module.css";

export interface AppShellProps {
  /** 画面の名前。h1 と document.title にする */
  title: string;
  /** 伝票の番号の欄（受注番号など） */
  number?: { label: string; value: ReactNode };
  /** ログインの前の画面の形（利用者・知らせ・メニュー・期限切れを出さない） */
  anonymous?: boolean;
  /** 左のメニューを出さない（入口を本体に出すメニューの画面） */
  hideMenu?: boolean;
  /** 見出しの右に足すもの（セッションの期限・ログアウト） */
  headerTools?: ReactNode;
  children: ReactNode;
}

export function AppShell({ title, number, anonymous, hideMenu, headerTools, children }: AppShellProps) {
  const menuId = useId();
  const location = useLocation();
  const { pathname } = location;
  const { user, menu, notices, helpTo, helpHidden, passwordChangeTo, loginTo, sessionExpired, menuOpen, setMenuOpen } = useShell();

  useEffect(() => {
    document.title = title;
  }, [title]);

  const restricted = user?.mustChangePassword === true;
  const open = [passwordChangeTo, helpTo, ...(sessionExpired ? [loginTo] : [])];
  if (restricted && !open.includes(pathname)) {
    return <Navigate to={passwordChangeTo} replace />;
  }
  const hasMenu = !anonymous && !hideMenu && !restricted && menu.length > 0;
  const shownUser = anonymous ? null : user;
  // ヘルプを開くときは元の画面を覚える（戻ると入力が残る）
  const helpState = (to: string) => (to === helpTo && pathname !== helpTo ? { from: location } : undefined);

  return (
    <div className={styles.shell}>
      <header className={styles.header}>
        {number && (
          <dl className={styles.number}>
            <dt>{number.label}</dt>
            <dd>{number.value}</dd>
          </dl>
        )}
        <div className={styles.heading}>
          {hasMenu && (
            <button type="button" aria-expanded={menuOpen} aria-controls={menuId} onClick={() => setMenuOpen(!menuOpen)}>
              {menuOpen ? "メニューを閉じる" : "メニューを開く"}
            </button>
          )}
          <h1>{title}</h1>
        </div>
        <div className={styles.who}>
          {shownUser && (
            <>
              <span>{shownUser.name}</span>
              {shownUser.role && <span className={styles.role}>{shownUser.role}</span>}
            </>
          )}
          {!anonymous && notices !== undefined && <div className={styles.notices}>知らせ {notices}</div>}
          {!helpHidden && (
            <Link to={helpTo} state={helpState(helpTo)}>
              ヘルプ・問合せ窓口
            </Link>
          )}
          {headerTools}
        </div>
      </header>
      <div className={styles.body}>
        {hasMenu && (
          <nav className={styles.menu} id={menuId} aria-label="メニュー" hidden={!menuOpen}>
            {menu.map((group) => (
              <div key={group.label} className={styles.group}>
                <span className={styles.groupName}>{group.label}</span>
                <ul>
                  {group.items.map((item) => (
                    <li key={item.label}>
                      <NavLink to={item.to} end={item.end} state={helpState(item.to)}>
                        {item.label}
                      </NavLink>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </nav>
        )}
        <main className={styles.main}>
          {restricted && <Message {...messageForCode("PASSWORD_CHANGE_REQUIRED")} />}
          {!anonymous && sessionExpired && (
            <Message {...messageForCode("UNAUTHENTICATED")}>
              <Link to={loginTo}>ログインに戻る</Link>
            </Message>
          )}
          {children}
        </main>
      </div>
    </div>
  );
}
