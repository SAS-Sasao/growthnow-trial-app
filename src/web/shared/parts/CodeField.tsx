// PA-05 コードで名前を引く欄
import { useCallback, useEffect, useId, useRef, useState, type InputHTMLAttributes } from "react";
import { message, messageFromError } from "../messages";
import { following, requiredError } from "../validation";
import styles from "./CodeField.module.css";
import { FieldError } from "./FieldError";
import { useLeft } from "./FieldRound";
import { RequiredMark } from "./Fields";
import { isComposing } from "./ime";
import { PickerDialog, type PickerDialogProps, type PickerOptions } from "./PickerDialog";
import type { PickerDefinition, PickerRow } from "./pickers";
import { useWorking } from "./working";

export interface CodeMatch {
  code: string;
  name: string;
}

export interface CodePicker<C extends string, R extends string> {
  definition: PickerDefinition<C, R>;
  search: PickerDialogProps<C, R>["search"];
  codeOf: (row: PickerRow<R>) => string;
  options?: PickerOptions<C>;
}

export interface CodeFieldProps<C extends string, R extends string> {
  label: string;
  /** 共通メッセージの {対象} */
  subject: string;
  value: string;
  onChange: (code: string) => void;
  /** コード、または名前とカナの一部で引く。候補が複数なら配列、無ければ null */
  lookup: (input: string) => Promise<CodeMatch | readonly CodeMatch[] | null>;
  /** 引けた結果。値が変わった時点・空・引けない・失敗では null（前の名前や単価を残さない） */
  onResolved?: (match: CodeMatch | null) => void;
  picker?: CodePicker<C, R>;
  /** 小窓を開くボタンの文字を「探す」にする（幅の狭い登録の欄）。読み上げの名前は小窓の題のまま */
  shortPicker?: boolean;
  /** 引けた名前を欄のそばに出さない（読み上げには残す）。名前を別の行に出す画面で使う */
  hideName?: boolean;
  hint?: string;
  required?: boolean;
  /** 画面の確認で出た誤り */
  error?: string;
  /** 登録を押したときに true。触っていない空の欄にも必須の文を出す */
  showErrors?: boolean;
  /** 名前を画面に出さない（読み上げには残す）。表の中で列の見出しが名前になるとき */
  hideLabel?: boolean;
  /** 欄に足す属性（明細の表の中で使うときの LineInputProps） */
  inputProps?: Pick<InputHTMLAttributes<HTMLInputElement>, "aria-label" | "aria-invalid" | "aria-describedby">;
}

type State =
  | { kind: "idle" | "loading" }
  | { kind: "found"; match: CodeMatch }
  | { kind: "candidates"; matches: readonly CodeMatch[] }
  | { kind: "error"; text: string };

export function CodeField<C extends string = never, R extends string = never>({
  label,
  subject,
  value,
  onChange,
  lookup,
  onResolved,
  picker,
  shortPicker = false,
  hideName = false,
  hint,
  required = false,
  error,
  showErrors,
  hideLabel,
  inputProps,
}: CodeFieldProps<C, R>) {
  const id = useId();
  const { working, typed: locked } = useWorking();
  const input = useRef<HTMLInputElement>(null);
  const sequence = useRef(0);
  const typed = useRef(false);
  const [state, setState] = useState<State>({ kind: "idle" });
  const [open, setOpen] = useState(false);
  // 呼び出し側が関数を作り直しても引き直さないように、最新のものを持つ
  const calls = useRef({ lookup, onChange, onResolved, subject });
  calls.current = { lookup, onChange, onResolved, subject };

  const resolve = useCallback(async (text: string) => {
    const turn = ++sequence.current;
    typed.current = false;
    calls.current.onResolved?.(null);
    if (text.trim() === "") {
      setState({ kind: "idle" });
      return;
    }
    setState({ kind: "loading" });
    try {
      const found = await calls.current.lookup(text.trim());
      if (turn !== sequence.current) return;
      const matches: readonly CodeMatch[] = found === null ? [] : "code" in found ? [found] : found;
      const match = matches[0];
      if (matches.length > 1) {
        setState({ kind: "candidates", matches });
      } else if (!match) {
        setState({ kind: "error", text: message("MSG-C22", { 対象: calls.current.subject }).text });
      } else {
        setState({ kind: "found", match });
        if (match.code !== text) calls.current.onChange(match.code);
        calls.current.onResolved?.(match);
      }
    } catch (failure) {
      if (turn !== sequence.current) return;
      setState({ kind: "error", text: messageFromError(failure, { 対象: calls.current.subject }).text });
    }
  }, []);

  // 欄が消えた後に返った返事は捨てる
  useEffect(
    () => () => {
      sequence.current += 1;
    },
    [],
  );

  // 打ち込み以外で値が変わったとき（初めの値・小窓で選んだ値・条件を消した）は引き直す
  const shown = useRef<string | null>(null);
  shown.current = state.kind === "found" ? state.match.code : null;
  useEffect(() => {
    if (!typed.current && value !== shown.current) void resolve(value);
  }, [value, resolve]);

  // 一度入って出た後は、必須の欄が空なら知らせる（PA-15 の欄と同じ）
  const { left, leave } = useLeft();
  const emptyText = (left || showErrors) && required ? requiredError(label, value) : undefined;
  const errorText = state.kind === "error" ? state.text : (error ?? emptyText);
  const described = [inputProps?.["aria-describedby"], hint && `${id}-hint`, errorText && `${id}-error`, `${id}-name`]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={styles.root}>
      <label htmlFor={id} className={hideLabel ? "ui-visually-hidden" : styles.label}>
        {label}
        {required && <RequiredMark />}
      </label>
      <div className={styles.row}>
        <input
          {...locked}
          ref={input}
          id={id}
          type="text"
          className={styles.code}
          value={value}
          aria-required={required || undefined}
          autoComplete="off"
          aria-label={inputProps?.["aria-label"]}
          aria-invalid={errorText ? true : inputProps?.["aria-invalid"]}
          aria-describedby={described}
          onChange={(e) => {
            typed.current = true;
            sequence.current += 1;
            setState({ kind: "idle" });
            onResolved?.(null);
            onChange(e.target.value);
          }}
          onKeyDown={(e) => {
            if (e.key !== "Enter" || e.ctrlKey || e.metaKey) return;
            // 変換の確定では引かない。外側の検索も起こさない
            if (isComposing(e)) {
              e.preventDefault();
              return;
            }
            // 引けた後（と空の欄）は Enter を止めない（検索条件では、そのまま探せる）
            if (value === "" || (state.kind === "found" && state.match.code === value)) return;
            e.preventDefault();
            void resolve(value);
          }}
          onBlur={(e) => {
            leave(e);
            if (typed.current) void resolve(value);
          }}
        />
        {picker && (
          <button
            type="button"
            aria-label={shortPicker ? picker.definition.title : undefined}
            onClick={() => !working && setOpen(true)}
          >
            {shortPicker ? "探す" : picker.definition.title}
          </button>
        )}
        <span id={`${id}-name`} className={hideName ? "ui-visually-hidden" : styles.name} aria-live="polite">
          {state.kind === "found" ? state.match.name : state.kind === "loading" ? "名前を引いています。" : ""}
        </span>
      </div>
      {hint && (
        <span id={`${id}-hint`} className={styles.hint}>
          {hint}
        </span>
      )}
      <FieldError id={`${id}-error`} text={errorText} aria-live="polite" />
      {state.kind === "candidates" && (
        <ul className={styles.candidates} aria-label={following(label, "の候補")}>
          {state.matches.map((match) => (
            <li key={match.code}>
              <button
                type="button"
                onClick={() => {
                  if (working) return;
                  sequence.current += 1;
                  typed.current = false;
                  setState({ kind: "found", match });
                  onChange(match.code);
                  onResolved?.(match);
                  input.current?.focus();
                }}
              >
                <span className={styles.code}>{match.code}</span> {match.name}
              </button>
            </li>
          ))}
        </ul>
      )}
      {picker && (
        <PickerDialog
          open={open}
          definition={picker.definition}
          search={picker.search}
          options={picker.options}
          returnFocusRef={input}
          onClose={() => setOpen(false)}
          onSelect={(row) => {
            typed.current = false;
            const code = picker.codeOf(row);
            if (code === value) void resolve(code);
            else onChange(code);
          }}
        />
      )}
    </div>
  );
}
