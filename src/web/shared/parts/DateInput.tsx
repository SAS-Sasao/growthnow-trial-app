// PA-15 日付の入力。登録の欄（Fields）と検索条件の範囲（SearchPanel）が使う。
// 途中まで入れた中身は、値が空のまま変わらず change が起きないので、キーを離したときと欄を出たときにも見る
import { useEffect, useRef, type InputHTMLAttributes } from "react";
import { incomplete, read, shown } from "../screen/DateEntry";

export type DateInputProps = Omit<InputHTMLAttributes<HTMLInputElement>, "type" | "value" | "onChange"> & {
  type: "date" | "datetime-local";
  /** 日付か空。途中までのときは DateEntry の印の値 */
  value: string;
  onChange: (value: string) => void;
};

export function DateInput({ value, onChange, onKeyUp, onBlur, ...rest }: DateInputProps) {
  const input = useRef<HTMLInputElement>(null);
  const see = (element: HTMLInputElement) => {
    const next = read({ value: element.value, half: element.validity.badInput });
    if (next !== value) onChange(next);
  };

  // 値と欄の中身を合わせる。画面が空にしたら途中までの中身も消し、欄が作り直されて中身が無ければ値を空にする
  useEffect(() => {
    const element = input.current;
    if (!element) return;
    const half = element.validity.badInput;
    if (value === "" && half) element.value = "";
    if (incomplete(value) && !half) onChange("");
    // 値が変わったときだけ
  }, [value]);

  return (
    <input
      {...rest}
      ref={input}
      data-half={incomplete(value) ? "" : undefined}
      value={shown(value)}
      onChange={(e) => see(e.currentTarget)}
      onKeyUp={(e) => {
        see(e.currentTarget);
        onKeyUp?.(e);
      }}
      onBlur={(e) => {
        see(e.currentTarget);
        onBlur?.(e);
      }}
    />
  );
}
