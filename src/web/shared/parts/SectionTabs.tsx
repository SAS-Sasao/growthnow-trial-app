// PA-27 区画のタブ。並び（SectionTabs）と、タブごとの区画（TabPanel）に分ける。印の付け方と矢印で移る先は screen/SectionTabs.ts。
// 閉じている区画も残しておき、入れかけの値と誤りを消さない
import type { KeyboardEvent, ReactNode } from "react";
import { marks, move } from "../screen/SectionTabs";
import styles from "./SectionTabs.module.css";

export interface SectionTab {
  name: string;
  /** 保存していない入力がある */
  input?: boolean;
  /** 誤りの数。入力中より先に出す */
  errors?: number;
  /** 登録するまで押せない など */
  disabled?: boolean;
}

export interface SectionTabsProps {
  /** タブと区画を結ぶ名前。同じ値を TabPanel の tabs に渡す（useId の値） */
  id: string;
  /** 並びの名前（読み上げに使う） */
  label: string;
  tabs: readonly SectionTab[];
  /** 開いているタブの名前 */
  current: string;
  onSelect: (name: string) => void;
  /** 並びの右の端に出す短い案内 */
  note?: ReactNode;
}

const key = (name: string) => name.replace(/\s+/g, "_");
const tabId = (id: string, name: string) => `${id}-tab-${key(name)}`;
const panelId = (id: string, name: string) => `${id}-panel-${key(name)}`;

/** タブを開き、その名前を選ぶ（矢印のキーと、帯の F7・F8） */
export function openTab({ id, onSelect }: Pick<SectionTabsProps, "id" | "onSelect">, name: string) {
  onSelect(name);
  document.getElementById(tabId(id, name))?.focus();
}

export function SectionTabs({ id, label, tabs, current, onSelect, note }: SectionTabsProps) {
  const onKeyDown = (e: KeyboardEvent) => {
    if (e.ctrlKey || e.altKey || e.metaKey || e.shiftKey) return;
    const next = move({
      tabs: tabs.map((t) => t.name),
      disabled: tabs.filter((t) => t.disabled).map((t) => t.name),
      current,
      key: e.key,
    });
    if (next === current) return;
    e.preventDefault();
    openTab({ id, onSelect }, next);
  };
  return (
    <div className={styles.bar}>
      <div className={styles.tabs} role="tablist" aria-label={label} onKeyDown={onKeyDown}>
        {tabs.map(({ name, input = false, errors = 0, disabled }) => {
          const { mark, count, read } = marks({ input, errors });
          const open = name === current;
          return (
            <button
              key={name}
              type="button"
              role="tab"
              id={tabId(id, name)}
              aria-controls={panelId(id, name)}
              aria-selected={open}
              aria-disabled={disabled || undefined}
              tabIndex={open ? 0 : -1}
              onClick={() => !disabled && onSelect(name)}
            >
              {name}
              {count !== null ? (
                <>
                  <span className={styles.wrong} aria-hidden="true">{` ${mark} ${count}`}</span>
                  <span className="ui-visually-hidden">{` ${read}`}</span>
                </>
              ) : (
                mark && <span className={styles.typing}>{` ${mark}`}</span>
              )}
            </button>
          );
        })}
      </div>
      {note && <div className={styles.note}>{note}</div>}
    </div>
  );
}

export function TabPanel({
  tabs,
  name,
  current,
  children,
}: {
  tabs: string;
  name: string;
  current: string;
  children: ReactNode;
}) {
  return (
    <div
      role="tabpanel"
      id={panelId(tabs, name)}
      aria-labelledby={tabId(tabs, name)}
      hidden={name !== current}
      className={styles.panel}
    >
      {children}
    </div>
  );
}
