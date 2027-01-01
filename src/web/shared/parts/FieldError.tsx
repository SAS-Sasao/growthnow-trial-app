// 欄の下の誤り（PA-15 ほか）。欄の aria-describedby から id で指す
import type { HTMLAttributes } from "react";
import { SYMBOLS } from "../symbols";
import styles from "./FieldError.module.css";

export type FieldErrorProps = Omit<HTMLAttributes<HTMLSpanElement>, "children"> & {
  /** 無いときは中身の無い枠だけを置く（aria-live で後から文を入れる欄） */
  text?: string;
};

export function FieldError({ text, className, ...rest }: FieldErrorProps) {
  return (
    <span data-field-error {...rest} className={[styles.error, className].filter(Boolean).join(" ")}>
      {text && (
        <>
          <span aria-hidden="true">{SYMBOLS.エラー} </span>
          {text}
        </>
      )}
    </span>
  );
}
