// 画面の型の土台。上の帯 → 知らせ → 型ごとの区画 → 下に固定した操作の帯の順。データの取得はしない。
// 利用者・メニュー・仮のパスワードの制限は ShellProvider から AppShell が読む
import type { ReactNode } from "react";
import { ActionBar, type Action, type SearchKeys } from "../parts/ActionBar";
import { AppShell, type AppShellProps } from "../parts/AppShell";
import type { SectionTabsProps } from "../parts/SectionTabs";
import { WorkingContext } from "../parts/working";
import styles from "./PageFrame.module.css";

export interface FrameProps {
  title: string;
  /** 選んだ 1 件の番号の欄（本体の上） */
  number?: AppShellProps["number"];
  /** 操作の帯に置く部品（CSV と PDF の出力） */
  tools?: ReactNode;
  /** 画面の中に残す知らせ（注意・エラー・同時更新）。見出しのすぐ下に出る */
  alerts?: ReactNode;
  /** 操作。戻るは上の帯の左、ほかは下の帯に出る */
  actions?: readonly Action[];
  /** 検索条件の操作（F3 探す・F4 条件を消す） */
  keys?: SearchKeys;
  /** 画面の区画のタブ（F7 前のタブ・F8 次のタブ）。SectionTabs に渡す物と同じ。区画がまだ出ていない間は、どのタブも disabled にする */
  sectionTabs?: SectionTabsProps;
  /** 下の帯の右の端に出す短い案内 */
  tip?: string;
  /** 下の帯の、処理の途中を知らせる所に出す短い知らせ */
  notice?: string;
  /** 登録の欄に出す別の 1 件を読んでいる間 true。読み終わると替わるので、欄を直せなくする */
  reading?: boolean;
}

type PageFrameProps = FrameProps &
  Pick<AppShellProps, "anonymous" | "centered" | "bare" | "hideMenu" | "headerTools" | "ownNotice" | "screenId"> & {
    pattern: string;
    children: ReactNode;
  };

export function PageFrame({
  pattern,
  alerts,
  actions = [],
  tools,
  keys,
  sectionTabs,
  tip,
  notice,
  reading,
  children,
  ...shell
}: PageFrameProps) {
  return (
    <div data-pattern={pattern}>
      <AppShell {...shell}>
        <WorkingContext.Provider value={actions.some((a) => a.busy) ? "busy" : reading ? "reading" : ""}>
          {alerts && <div className={styles.alerts}>{alerts}</div>}
          {children}
        </WorkingContext.Provider>
        <ActionBar
          actions={actions}
          tools={tools}
          keys={keys}
          tabs={sectionTabs}
          tip={tip}
          notice={notice}
          anonymous={shell.anonymous}
        />
      </AppShell>
    </div>
  );
}

/** 型の区画。名前は読み上げに伝える。中身が無ければ区画ごと出さない */
export function Zone({
  name,
  children,
  narrow,
  fill,
}: {
  name: string;
  children?: ReactNode;
  narrow?: boolean;
  fill?: boolean;
}) {
  if (children === undefined || children === null || children === false || children === "") return null;
  return (
    <section
      aria-label={name}
      className={[styles.zone, narrow && styles.narrow, fill && styles.fill].filter(Boolean).join(" ")}
    >
      {children}
    </section>
  );
}
