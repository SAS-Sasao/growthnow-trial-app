// PA-14 上の帯。左に戻るのボタンと画面の名前、右に氏名・役割・ヘルプの入口。利用者は ShellProvider から読む
import { createContext, useEffect, useState, type ReactNode } from "react";
import { Link, Navigate, useLocation } from "react-router";
import { messageForCode } from "../messages";
import { Message } from "./Message";
import { useShell } from "./ShellProvider";
import styles from "./AppShell.module.css";

/** 上の帯の、画面の名前の左の場所。操作の帯（ActionBar）が戻るのボタンをここに描く */
export const BackSlot = createContext<HTMLElement | null>(null);

export interface AppShellProps {
  /** 画面の名前。h1 と document.title にする */
  title: string;
  /** 選んだ 1 件の番号の欄（受注番号など）。本体の上に出す */
  number?: { label: string; value: ReactNode };
  /** ログインの前の画面の形（利用者・知らせ・メニュー・期限切れを出さない） */
  anonymous?: boolean;
  /** 本体の中身を、帯を除いた場所の中央に置く */
  centered?: boolean;
  /** 上の帯を出さない（ログインの画面だけ）。画面の名前（h1）は中身が持つ（SC-11） */
  bare?: boolean;
  /** 使わない（左の縦のメニューをなくした）。渡している所を直したら消す */
  hideMenu?: boolean;
  /** 見出しの右に足すもの（セッションの期限・ログアウト） */
  headerTools?: ReactNode;
  children: ReactNode;
}

/** 新しいタブで開くヘルプの URL。印を付け、開いた側で「開いた画面へ戻る」を出す（SC-34） */
export const newTabHelp = (helpTo: string) => (helpTo === "/help" ? "/help?tab=1" : helpTo);

export function AppShell({ title, number, anonymous, centered, bare, headerTools, children }: AppShellProps) {
  const { pathname } = useLocation();
  const { user, notices, helpTo, helpHidden, passwordChangeTo, loginTo, sessionExpired } = useShell();
  const [backSlot, setBackSlot] = useState<HTMLElement | null>(null);

  useEffect(() => {
    document.title = title;
  }, [title]);

  const restricted = user?.mustChangePassword === true;
  const open = [passwordChangeTo, helpTo, ...(sessionExpired ? [loginTo] : [])];
  if (restricted && !open.includes(pathname)) {
    return <Navigate to={passwordChangeTo} replace />;
  }
  const shownUser = anonymous ? null : user;

  return (
    <div className={styles.shell}>
      {!bare && (
        <header className={styles.header}>
          <div className={styles.slot} ref={setBackSlot} />
          <h1>{title}</h1>
          <div className={styles.who}>
            {shownUser && (
              <>
                <span>{shownUser.name}</span>
                {shownUser.role && <span className={styles.role}>{shownUser.role}</span>}
              </>
            )}
            {!anonymous && notices !== undefined && <div className={styles.notices}>知らせ {notices}</div>}
            {/* 新しいタブで開き、今の画面の入力をそのまま残す */}
            {!anonymous && !helpHidden && pathname !== helpTo && (
              <Link to={newTabHelp(helpTo)} target="_blank">
                ヘルプ・問合せ窓口
              </Link>
            )}
            {headerTools}
          </div>
        </header>
      )}
      <main className={styles.main} data-centered={centered || undefined}>
        {restricted && <Message {...messageForCode("PASSWORD_CHANGE_REQUIRED")} />}
        {!anonymous && sessionExpired && (
          <Message {...messageForCode("UNAUTHENTICATED")}>
            <Link to={loginTo}>ログインに戻る</Link>
          </Message>
        )}
        {number && (
          <dl className={styles.number}>
            <dt>{number.label}</dt>
            <dd>{number.value}</dd>
          </dl>
        )}
        <BackSlot.Provider value={backSlot}>{children}</BackSlot.Provider>
      </main>
    </div>
  );
}
