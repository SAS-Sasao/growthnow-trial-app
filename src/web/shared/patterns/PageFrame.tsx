// 画面の型の土台。見出し → 知らせ → 型ごとの区画 → 下に固定した操作の帯の順。データの取得はしない。
// 利用者・メニュー・仮のパスワードの制限は ShellProvider から AppShell が読む
import type { ReactNode } from "react";
import { ActionBar, type Action, type SearchKeys } from "../parts/ActionBar";
import { AppShell, type AppShellProps } from "../parts/AppShell";
import { ToastRegion, type Toast } from "../parts/Message";
import styles from "./PageFrame.module.css";

export interface FrameProps {
  title: string;
  /** 伝票の番号の欄（見出しの左上） */
  number?: AppShellProps["number"];
  /** 操作の帯に置く部品（CSV と PDF の出力） */
  tools?: ReactNode;
  /** 画面の中に残す知らせ（注意・エラー・同時更新）。見出しのすぐ下に出る */
  alerts?: ReactNode;
  /** 右上に重ねる知らせ（完了は消える） */
  toasts?: { items: readonly Toast[]; onDismiss: (id: Toast["id"]) => void };
  /** 操作の帯 */
  actions?: readonly Action[];
  /** 検索条件の操作（F3 探す・F4 条件を消す） */
  keys?: SearchKeys;
}

type PageFrameProps = FrameProps & Pick<AppShellProps, "anonymous" | "hideMenu" | "headerTools"> & { pattern: string; children: ReactNode };

export function PageFrame({ pattern, alerts, toasts, actions, tools, keys: _keys, children, ...shell }: PageFrameProps) {
  return (
    <div data-pattern={pattern}>
      <AppShell {...shell}>
        {alerts && <div className={styles.alerts}>{alerts}</div>}
        {children}
        {(actions || tools) && <ActionBar actions={actions ?? []} tools={tools} />}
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
