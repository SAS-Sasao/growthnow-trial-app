// PA-10 区分の値。記号と文字を同じ幅の細い枠（はんこの欄）に入れる
import type { HTMLAttributes } from "react";
import { STATUS_SYMBOLS, statusTone, type StatusKind, type StatusTone, type StatusValue } from "../statuses";
import styles from "./StatusMark.module.css";

type Attributes = Omit<HTMLAttributes<HTMLSpanElement>, "children">;

type ByKind = { [K in StatusKind]: { kind: K; status: StatusValue<K> } }[StatusKind];

/** 色と記号は区分の表（statuses.ts）で決まる。kind はその値の区分 */
export type StatusMarkProps = Attributes & ByKind;

export function StatusMark({ kind, status, ...rest }: StatusMarkProps) {
  return <ToneMark {...rest} tone={statusTone(kind, status)} label={status} />;
}

/** 色の役割を直に渡す形。共有の部品と見本の中だけで使う（index.ts からは出さない） */
export function ToneMark({
  tone,
  label,
  className,
  ...rest
}: Attributes & { tone: StatusTone | undefined; label: string }) {
  return (
    <span {...rest} className={[styles.mark, className].filter(Boolean).join(" ")} data-tone={tone}>
      {tone && <span aria-hidden="true">{STATUS_SYMBOLS[tone]}</span>}
      <span>{label}</span>
    </span>
  );
}
