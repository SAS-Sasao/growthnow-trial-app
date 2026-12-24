// PT-04 の対象の切り替え。藍の塗りは主な操作だけなので、選んだ対象は面と太字と下の線で示す
import styles from "./TargetTabs.module.css";

export interface TargetTabsProps {
  items: readonly { value: string; label: string }[];
  value: string;
  onChange: (value: string) => void;
}

export function TargetTabs({ items, value, onChange }: TargetTabsProps) {
  return (
    <div className={styles.tabs} role="group" aria-label="対象">
      {items.map((item) => (
        <button key={item.value} type="button" aria-pressed={item.value === value} onClick={() => onChange(item.value)}>
          {item.label}
        </button>
      ))}
    </div>
  );
}
