// PA-15 入力の欄。名前・必須の文字・入れ方の例・欄の下の誤りを同じ形で持つ。誤りの文は validation.ts と同じ
import {
  useEffect,
  useId,
  useImperativeHandle,
  useLayoutEffect,
  useRef,
  useState,
  type FocusEvent,
  type InputHTMLAttributes,
  type ReactNode,
  type Ref,
  type SelectHTMLAttributes,
} from "react";
import { HALF_TEXT, incomplete } from "../screen/DateEntry";
import { partial, plain, shown } from "../screen/NumberEntry";
import { dateRangeError, numberError, requiredError as emptyError } from "../validation";
import { DateInput } from "./DateInput";
import { FieldError } from "./FieldError";
import { useLeft } from "./FieldRound";
import styles from "./Fields.module.css";
import { useWorking } from "./working";

/** 欄の外から足す名前と誤り（明細の表の LineInputProps をそのまま渡せる） */
export type FieldInputProps = Pick<
  InputHTMLAttributes<HTMLInputElement>,
  "aria-label" | "aria-invalid" | "aria-describedby"
>;

export interface FieldCommonProps {
  label: string;
  required?: boolean;
  /** 画面や API の確認で分かった誤り。部品の中の確認より先に出す */
  error?: string;
  /** 登録を押したときに true。触っていない欄の誤りも見せる */
  showErrors?: boolean;
  /** 入れ方の例 */
  hint?: string;
  /** 名前を画面に出さない（読み上げには残す）。表の中で列の見出しが名前になるとき */
  hideLabel?: boolean;
  inputProps?: FieldInputProps;
}

export interface FieldOption {
  value: string;
  label: string;
  disabled?: boolean;
}

/** 値がそのまま表示の言葉の選択肢 */
export const choicesOf = (values: readonly string[]): FieldOption[] => values.map((value) => ({ value, label: value }));

interface ControlAttributes {
  id: string;
  "aria-label"?: string;
  "aria-required"?: true;
  "aria-invalid"?: InputHTMLAttributes<HTMLInputElement>["aria-invalid"];
  "aria-describedby"?: string;
}

const join = (...ids: (string | false | undefined)[]) => ids.filter(Boolean).join(" ") || undefined;

/** 「必須」の印（CodeField と同じものを使う） */
export function RequiredMark() {
  return (
    <span className={styles.required} aria-hidden="true">
      必須
    </span>
  );
}

type ShellProps = Omit<FieldCommonProps, "showErrors"> & {
  id?: string;
  after?: ReactNode;
  children: (control: ControlAttributes) => ReactNode;
};

function FieldShell({ id, label, required, error, hint, hideLabel, inputProps, after, children }: ShellProps) {
  const autoId = useId();
  const controlId = id ?? autoId;
  const hintId = `${controlId}-hint`;
  const errorId = `${controlId}-error`;
  return (
    <div className={styles.field}>
      <label className={hideLabel ? "ui-visually-hidden" : styles.label} htmlFor={controlId}>
        {label}
        {required && <RequiredMark />}
      </label>
      <div className={styles.control}>
        {children({
          id: controlId,
          "aria-label": inputProps?.["aria-label"],
          "aria-required": required || undefined,
          "aria-invalid": error ? true : inputProps?.["aria-invalid"],
          "aria-describedby": join(inputProps?.["aria-describedby"], hint && hintId, error && errorId),
        })}
        {after}
      </div>
      {hint && (
        <span className={styles.hint} id={hintId}>
          {hint}
        </span>
      )}
      {error && <FieldError id={errorId} text={error} />}
    </div>
  );
}

/** 一度入って出た後か、登録を押した後は、必須の欄が空なら知らせる */
function useRequiredError(
  label: string,
  required: boolean | undefined,
  value: string | readonly string[] | boolean,
  showErrors: boolean | undefined,
  { resetKey = 0, choose = false }: { resetKey?: number; choose?: boolean } = {},
) {
  const { left, leave } = useLeft(resetKey);
  const visible = left || showErrors === true;
  return { visible, requiredError: visible && required ? emptyError(label, value, choose) : undefined, leave };
}

type NativeInput = Omit<InputHTMLAttributes<HTMLInputElement>, "value" | "onChange" | "required" | "type">;

export type TextFieldProps = FieldCommonProps &
  NativeInput & {
    value: string;
    onChange: (value: string) => void;
    type?: "text" | "search" | "email" | "tel";
    /** 番号・コードの欄は番号の書体にする */
    code?: boolean;
    ref?: Ref<HTMLInputElement>;
    /** 形の確認（validation.ts）。欄を離れた後と登録を押した後に、空でない値を確かめる */
    check?: (value: string) => string | undefined;
  };

export function TextField({
  label,
  required,
  error,
  showErrors,
  hint,
  hideLabel,
  inputProps,
  id,
  value,
  onChange,
  code,
  type = "text",
  onBlur,
  className,
  check,
  ...rest
}: TextFieldProps) {
  const { visible, requiredError, leave } = useRequiredError(label, required, value, showErrors);
  const { typed } = useWorking();
  const formatError = visible && value !== "" ? check?.(value) : undefined;
  return (
    <FieldShell
      id={id}
      label={label}
      required={required}
      hint={hint}
      hideLabel={hideLabel}
      inputProps={inputProps}
      error={error ?? requiredError ?? formatError}
    >
      {(control) => (
        <input
          {...rest}
          {...control}
          {...typed}
          type={type}
          className={[code && styles.code, className].filter(Boolean).join(" ") || undefined}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onBlur={(e) => {
            leave(e);
            onBlur?.(e);
          }}
        />
      )}
    </FieldShell>
  );
}

export type NumberFieldProps = FieldCommonProps &
  Omit<NativeInput, "min" | "max"> & {
    value: string;
    onChange: (value: string) => void;
    min?: number | string;
    max?: number | string;
    /** 入れてよい小数の桁数（既定は整数） */
    decimals?: number;
    unit?: string;
    /** 金額と単価。欄を離れている間だけ 3 桁ごとのカンマを付け、小数を decimals 桁にそろえる。カンマ付きと全角でも入れられ、onChange には数字だけを渡す */
    commas?: boolean;
    ref?: Ref<HTMLInputElement>;
  };

/**
 * 欄に入っているか。窓が閉じて焦点が戻る分は React の onFocus に届かない（画面を組み替えている間の出来事のため）ので、じかに受ける。
 * 入って値の見せ方が替わると選んでいた所が外れるので、押して入ったとき（押した所に入る）のほかは、Tab と同じに全部を選ぶ
 */
function useInside(watch: boolean) {
  const input = useRef<HTMLInputElement>(null);
  const pressed = useRef(false);
  const [inside, setInside] = useState(false);
  useEffect(() => {
    const element = input.current;
    if (!watch || !element) return;
    const quit = new AbortController();
    const on = (type: string, run: () => void) => element.addEventListener(type, run, { signal: quit.signal });
    on("pointerdown", () => (pressed.current = true));
    on("focus", () => setInside(true));
    on("blur", () => {
      pressed.current = false;
      setInside(false);
    });
    return () => quit.abort();
  }, [watch]);
  useLayoutEffect(() => {
    if (inside && !pressed.current) input.current?.select();
  }, [inside]);
  return { input, inside };
}

export function NumberField({
  label,
  required,
  error,
  showErrors,
  hint,
  hideLabel,
  inputProps,
  id,
  value,
  onChange,
  min,
  max,
  decimals = 0,
  unit,
  commas = false,
  onBlur,
  className,
  ref,
  ...rest
}: NumberFieldProps) {
  const { typed } = useWorking();
  const { requiredError, leave } = useRequiredError(label, required, value, showErrors);
  const { input, inside } = useInside(commas);
  useImperativeHandle(ref, () => input.current as HTMLInputElement, [input]);
  /** 欄にいる間に打った文字。数字だけに直した値で出し直すと、打っている所が動く */
  const [raw, setRaw] = useState("");
  const typing = commas && inside && plain(raw, decimals) === value;
  const wrong =
    typing && !showErrors && partial(raw, decimals) ? undefined : numberError(value, { min, max, decimals });
  const grouped = commas && !inside && value !== "" && !wrong;
  return (
    <FieldShell
      id={id}
      label={label}
      required={required}
      hint={hint}
      hideLabel={hideLabel}
      inputProps={inputProps}
      error={error ?? requiredError ?? wrong}
      after={unit && <span className={styles.unit}>{unit}</span>}
    >
      {(control) => (
        <input
          {...rest}
          {...control}
          ref={input}
          {...typed}
          type="text"
          inputMode={decimals > 0 ? "decimal" : "numeric"}
          className={[styles.number, className].filter(Boolean).join(" ")}
          value={grouped ? shown(value, decimals) : typing ? raw : value}
          onChange={(e) => {
            setRaw(e.target.value);
            onChange(commas ? plain(e.target.value, decimals) : e.target.value);
          }}
          onBlur={(e) => {
            setRaw("");
            leave(e);
            onBlur?.(e);
          }}
        />
      )}
    </FieldShell>
  );
}

export type DateFieldProps = FieldCommonProps &
  Omit<NativeInput, "min" | "max"> & {
    /** yyyy-mm-dd。途中まで入れた値は screen/DateEntry.ts の印になるので、送る前に incomplete で確かめる */
    value: string;
    onChange: (value: string) => void;
    /** 入れてよい範囲（yyyy-mm-dd） */
    min?: string;
    max?: string;
  };

export function DateField({
  label,
  required,
  error,
  showErrors,
  hint,
  hideLabel,
  inputProps,
  id,
  value,
  onChange,
  min,
  max,
  onBlur,
  ...rest
}: DateFieldProps) {
  const { visible, requiredError, leave } = useRequiredError(label, required, value, showErrors);
  const { typed } = useWorking();
  // 年を打っている途中で出ないように、欄を離れてから確かめる
  const half = incomplete(value);
  const dateError = !visible ? undefined : half ? HALF_TEXT : dateRangeError(value, min, max);
  return (
    <FieldShell
      id={id}
      label={label}
      required={required}
      hint={hint}
      hideLabel={hideLabel}
      inputProps={inputProps}
      error={error ?? requiredError ?? dateError}
    >
      {(control) => (
        <DateInput
          {...rest}
          {...control}
          {...typed}
          type="date"
          min={min}
          max={max}
          value={value}
          onChange={onChange}
          onBlur={(e) => {
            leave(e);
            onBlur?.(e);
          }}
        />
      )}
    </FieldShell>
  );
}

export type SelectFieldProps = FieldCommonProps &
  Omit<SelectHTMLAttributes<HTMLSelectElement>, "value" | "onChange" | "required" | "multiple"> & {
    value: string;
    onChange: (value: string) => void;
    options: readonly FieldOption[];
    /** 値を選んでいないときの選択肢の言葉。省くと出さない */
    placeholder?: string;
    ref?: Ref<HTMLSelectElement>;
  };

export function SelectField({
  label,
  required,
  error,
  showErrors,
  hint,
  hideLabel,
  inputProps,
  id,
  value,
  onChange,
  options,
  placeholder,
  onBlur,
  ...rest
}: SelectFieldProps) {
  const { working, chosen, closed } = useWorking();
  const { requiredError, leave } = useRequiredError(label, required, value, showErrors, { choose: true });
  return (
    <FieldShell
      id={id}
      label={label}
      required={required}
      hint={hint}
      hideLabel={hideLabel}
      inputProps={inputProps}
      error={error ?? requiredError}
    >
      {(control) => (
        <select
          {...rest}
          {...control}
          {...chosen}
          {...closed}
          value={value}
          onChange={(e) => {
            if (!working) onChange(e.target.value);
          }}
          onBlur={(e) => {
            leave(e);
            onBlur?.(e);
          }}
        >
          {placeholder !== undefined && <option value="">{placeholder}</option>}
          {options.map((o) => (
            <option key={o.value} value={o.value} disabled={o.disabled}>
              {o.label}
            </option>
          ))}
        </select>
      )}
    </FieldShell>
  );
}

export interface CheckFieldProps {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  required?: boolean;
  error?: string;
  showErrors?: boolean;
  hint?: string;
  hideLabel?: boolean;
  inputProps?: FieldInputProps;
  disabled?: boolean;
  name?: string;
  /** チェックの右に添える言葉（請求書を受け取る）。名前と並べて見せるだけで、読み上げの名前は label のまま */
  text?: string;
}

export function CheckField({
  label,
  checked,
  onChange,
  required,
  error,
  showErrors,
  hint,
  hideLabel,
  inputProps,
  disabled,
  name,
  text,
}: CheckFieldProps) {
  const { working, chosen } = useWorking();
  const id = useId();
  const { requiredError, leave } = useRequiredError(label, required, checked, showErrors);
  const shownError = error ?? requiredError;
  return (
    <div className={styles.field}>
      <label className={styles.check}>
        <input
          type="checkbox"
          name={name}
          checked={checked}
          disabled={disabled}
          aria-label={inputProps?.["aria-label"]}
          aria-required={required || undefined}
          aria-invalid={shownError ? true : inputProps?.["aria-invalid"]}
          aria-describedby={join(inputProps?.["aria-describedby"], hint && `${id}-hint`, shownError && `${id}-error`)}
          {...chosen}
          onChange={(e) => {
            if (!working) onChange(e.target.checked);
          }}
          onBlur={leave}
        />
        <span className={hideLabel ? "ui-visually-hidden" : styles.checkName}>{label}</span>
        {required && <RequiredMark />}
        {text && <span aria-hidden="true">{text}</span>}
      </label>
      {hint && (
        <span className={styles.hint} id={`${id}-hint`}>
          {hint}
        </span>
      )}
      {shownError && <FieldError id={`${id}-error`} text={shownError} />}
    </div>
  );
}

export type PasswordFieldProps = FieldCommonProps &
  NativeInput & {
    value: string;
    onChange: (value: string) => void;
    autoComplete: "current-password" | "new-password";
    /** 画面の側で値を空にしたときに変える。欄を出た扱いを戻し、空の誤りを出さない */
    resetKey?: number;
    /** 送るたびに変える値。変わると伏せ字に戻す（PA-26） */
    sendKey?: number;
    ref?: Ref<HTMLInputElement>;
  };

/** 目のアイコン。文字で見せている間は斜めの線を付ける */
function EyeIcon({ crossed }: { crossed: boolean }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z" />
      <circle cx="12" cy="12" r="3" />
      {crossed && <path d="M4 20 20 4" />}
    </svg>
  );
}

export function PasswordField({
  label,
  required,
  error,
  showErrors,
  hint,
  hideLabel,
  inputProps,
  id,
  value,
  onChange,
  onBlur,
  resetKey,
  sendKey,
  ...rest
}: PasswordFieldProps) {
  const { typed } = useWorking();
  // 文字で見せた時の印を覚え、送った後・失敗した後は伏せ字に戻る
  const now = `${resetKey ?? 0}:${sendKey ?? 0}`;
  const [shownAt, setShownAt] = useState<string | null>(null);
  const shown = shownAt === now;
  const { requiredError, leave } = useRequiredError(label, required, value, showErrors, { resetKey });
  return (
    <FieldShell
      id={id}
      label={label}
      required={required}
      hint={hint}
      hideLabel={hideLabel}
      inputProps={inputProps}
      error={error ?? requiredError}
    >
      {(control) => (
        <span className={styles.password}>
          <input
            {...rest}
            {...control}
            {...typed}
            type={shown ? "text" : "password"}
            spellCheck={false}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onBlur={(e) => {
              leave(e);
              onBlur?.(e);
            }}
          />
          <button
            type="button"
            className={styles.eye}
            aria-label={shown ? "パスワードを隠す" : "パスワードを表示"}
            // 欄の中の位置を変えない（押しても欄から焦点を奪わない）
            onMouseDown={(e) => e.preventDefault()}
            onClick={() => setShownAt(shown ? null : now)}
          >
            <EyeIcon crossed={shown} />
          </button>
        </span>
      )}
    </FieldShell>
  );
}

export type MultiSelectFieldProps = FieldCommonProps & {
  values: readonly string[];
  /** 選んだ値は options の順で返す */
  onChange: (values: string[]) => void;
  options: readonly FieldOption[];
};

export function MultiSelectField({
  label,
  required,
  error,
  showErrors,
  hint,
  hideLabel,
  inputProps,
  values,
  onChange,
  options,
}: MultiSelectFieldProps) {
  const { working, chosen } = useWorking();
  const id = useId();
  const { requiredError, leave } = useRequiredError(label, required, values, showErrors);
  const shownError = error ?? requiredError;
  const toggle = (value: string, on: boolean) => {
    if (working) return;
    onChange(options.map((o) => o.value).filter((v) => (v === value ? on : values.includes(v))));
  };
  // 欄の組の中で移る間は出さず、外へ出たときに確かめる
  const onBlur = (event: FocusEvent<HTMLFieldSetElement>) => {
    if (!event.currentTarget.contains(event.relatedTarget)) leave(event);
  };
  return (
    <fieldset
      className={styles.group}
      aria-label={inputProps?.["aria-label"]}
      aria-describedby={join(inputProps?.["aria-describedby"], hint && `${id}-hint`, shownError && `${id}-error`)}
      onBlur={onBlur}
    >
      <legend className={hideLabel ? "ui-visually-hidden" : styles.label}>
        {label}
        {required && <RequiredMark />}
      </legend>
      <div className={styles.choices}>
        {options.map((o) => (
          <label key={o.value} className={styles.check}>
            <input
              type="checkbox"
              checked={values.includes(o.value)}
              disabled={o.disabled}
              aria-invalid={shownError ? true : inputProps?.["aria-invalid"]}
              {...chosen}
              onChange={(e) => toggle(o.value, e.target.checked)}
            />
            {o.label}
          </label>
        ))}
      </div>
      {hint && (
        <span className={styles.hint} id={`${id}-hint`}>
          {hint}
        </span>
      )}
      {shownError && <FieldError id={`${id}-error`} text={shownError} />}
    </fieldset>
  );
}
