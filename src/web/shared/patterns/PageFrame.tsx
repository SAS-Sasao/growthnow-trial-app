// 画面の型の土台。上の帯 → 知らせ → 型ごとの区画 → 下に固定した操作の帯の順。データの取得はしない。
// 利用者・メニュー・仮のパスワードの制限は ShellProvider から AppShell が読む
import type { ReactNode } from "react";
import { ActionBar, type Action, type SearchKeys } from "../parts/ActionBar";
import { AppShell, type AppShellProps } from "../parts/AppShell";
import { ToastRegion, type Toast } from "../parts/Message";
import styles from "./PageFrame.module.css";

export interface FrameProps {
  title: string;
  /** 選んだ 1 件の番号の欄（本体の上） */
  number?: AppShellProps["number"];
  /** 操作の帯に置く部品（CSV と PDF の出力） */
  tools?: ReactNode;
  /** 画面の中に残す知らせ（注意・エラー・同時更新）。見出しのすぐ下に出る */
  alerts?: ReactNode;
  /** 右上に重ねる知らせ（完了は消える） */
  toasts?: { items: readonly Toast[]; onDismiss: (id: Toast["id"]) => void };
  /** 操作。戻るは上の帯の左、ほかは下の帯に出る */
  actions?: readonly Action[];
  /** 検索条件の操作（F3 探す・F4 条件を消す） */
  keys?: SearchKeys;
  /** 下の帯の右の端に出す短い案内 */
  tip?: string;
}

type PageFrameProps = FrameProps & Pick<AppShellProps, "anonymous" | "hideMenu" | "headerTools"> & { pattern: string; children: ReactNode };

export function PageFrame({ pattern, alerts, toasts, actions = [], tools, keys, tip, children, ...shell }: PageFrameProps) {
  return (
    <div data-pattern={pattern}>
      <AppShell {...shell}>
        {alerts && <div className={styles.alerts}>{alerts}</div>}
        {children}
        <ActionBar actions={actions} tools={tools} keys={keys} tip={tip} anonymous={shell.anonymous} />
        {toasts && <ToastRegion toasts={toasts.items} onDismiss={toasts.onDismiss} />}
      </AppShell>
    </div>
  );
}

/** 型の区画。名前は読み上げに伝える。中身が無ければ区画ごと出さない */
export function Zone({ name, children, narrow }: { name: string; children?: ReactNode; narrow?: boolean }) {
  if (children === undefined || children === null || children === false || children === "") return null;
  return (
    <section aria-label={name} className={narrow ? `${styles.zone} ${styles.narrow}` : styles.zone}>
      {children}
    </section>
  );
}
