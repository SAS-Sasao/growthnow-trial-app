// 入れかけの値の持ち方（登録の画面はどれもこれを使う）。読み直しても、まだ保存していない項目は残す
import { useState } from "react";

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

const pick = <T extends object>(from: T, keys: readonly (keyof T)[]): Partial<T> =>
  Object.fromEntries(keys.map((key) => [key, from[key]])) as Partial<T>;

/** 読み直した値へ入れかけを載せ直す（版の食い違いと操作の後の読み直しで、入れた値を消さない） */
function keepEdits<T extends object>(form: T, saved: T, loaded: T): T {
  const edited = (Object.keys(loaded) as (keyof T)[]).filter((key) => !same(form[key], saved[key]));
  return { ...loaded, ...pick(form, edited) };
}

/** identity が変わったら（別の行を開いた）入れかけを捨てて読んだ値にする */
export function useDraft<T extends object>(loaded: T, identity = "") {
  const [state, setState] = useState({ identity, form: loaded, saved: loaded, source: loaded });
  if (state.identity !== identity || !same(state.source, loaded)) {
    const form = state.identity === identity ? keepEdits(state.form, state.saved, loaded) : loaded;
    setState({ identity, form, saved: loaded, source: loaded });
  }
  return {
    form: state.form,
    saved: state.saved,
    dirty: !same(state.form, state.saved),
    set: (patch: Partial<T>) => setState((now) => ({ ...now, form: { ...now.form, ...patch } })),
    /** 入れかけを捨てる。keys を渡すと、その項目だけ */
    reset: (keys?: readonly (keyof T)[]) =>
      setState((now) => ({ ...now, form: keys ? { ...now.form, ...pick(now.saved, keys) } : now.saved })),
    dirtyIn: (keys: readonly (keyof T)[]) => keys.some((key) => !same(state.form[key], state.saved[key])),
    /** 送って保存できた項目は入れかけでなくする。次に読んだ値がそのまま入る */
    settle: (keys: readonly (keyof T)[]) => setState((now) => ({ ...now, saved: { ...now.saved, ...pick(now.form, keys) } })),
  };
}
