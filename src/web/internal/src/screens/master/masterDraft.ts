// 入れかけの値の持ち方。読み直しても、まだ保存していない項目は残す
import { useState } from "react";

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

function keepEdits<T extends object>(form: T, saved: T, loaded: T): T {
  const edited = (Object.keys(loaded) as (keyof T)[]).filter((key) => !same(form[key], saved[key]));
  return { ...loaded, ...Object.fromEntries(edited.map((key) => [key, form[key]])) };
}

/** identity が変わったら（別の行を開いた）入れかけを捨てて読んだ値にする */
export function useDraft<T extends object>(loaded: T, identity = "") {
  const [state, setState] = useState({ identity, form: loaded, saved: loaded });
  if (state.identity !== identity || !same(state.saved, loaded)) {
    const form = state.identity === identity ? keepEdits(state.form, state.saved, loaded) : loaded;
    setState({ identity, form, saved: loaded });
  }
  return {
    form: state.form,
    saved: state.saved,
    dirty: !same(state.form, state.saved),
    set: (patch: Partial<T>) => setState((now) => ({ ...now, form: { ...now.form, ...patch } })),
    reset: () => setState((now) => ({ ...now, form: now.saved })),
  };
}
