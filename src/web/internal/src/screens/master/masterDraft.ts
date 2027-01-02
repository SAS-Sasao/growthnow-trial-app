// 入れかけの値の持ち方（登録の画面はどれもこれを使う）。読み直しても、まだ保存していない項目は残す
import { useState } from "react";
import { useFieldLeft } from "../../../../shared/app/fieldLeft";
import { hold, release, versionOf, type Held, type Version } from "../../../../shared/screen/DraftVersion";

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

const pick = <T extends object>(from: T, keys: readonly (keyof T)[]): Partial<T> =>
  Object.fromEntries(keys.map((key) => [key, from[key]])) as Partial<T>;

/** 読み直した値へ入れかけを載せ直す（版の食い違いと操作の後の読み直しで、入れた値を消さない） */
function keepEdits<T extends object>(form: T, saved: T, loaded: T): T {
  const edited = (Object.keys(loaded) as (keyof T)[]).filter((key) => !same(form[key], saved[key]));
  return { ...loaded, ...pick(form, edited) };
}

/**
 * version は loaded の版。サーバーへ送る版は versionOf から取る（ほかの人の直しと重なった欄は、直し始めたときの版になる）。
 * identity が変わったら（別の行を開いた）入れかけを捨てて読んだ値にする
 */
export function useDraft<T extends object>(loaded: T, version: Version, identity = "") {
  // round は、欄の中身を入れ替えた回数（FieldRound に渡す）
  const [state, setState] = useState({
    identity,
    form: loaded,
    saved: loaded,
    source: loaded,
    version,
    held: {} as Held,
    round: 0,
  });
  if (state.identity !== identity || state.version !== version || !same(state.source, loaded)) {
    const kept = state.identity === identity;
    const form = kept ? keepEdits(state.form, state.saved, loaded) : loaded;
    const held = kept ? hold({ ...state, form, loaded }) : {};
    setState({ identity, form, saved: loaded, source: loaded, version, held, round: state.round + (kept ? 0 : 1) });
  }
  useFieldLeft(() => {
    if (Object.keys(state.held).length > 0) setState((now) => ({ ...now, held: release(now) }));
  });
  return {
    form: state.form,
    saved: state.saved,
    round: state.round,
    dirty: !same(state.form, state.saved),
    set: (patch: Partial<T>) => setState((now) => ({ ...now, form: { ...now.form, ...patch } })),
    /** keys を保存するときに送る版 */
    versionOf: (keys: readonly (keyof T & string)[]) => versionOf({ ...state, keys }),
    /** 入れかけを捨てる。keys を渡すと、その項目だけ */
    reset: (keys?: readonly (keyof T)[]) =>
      setState((now) => ({
        ...now,
        form: keys ? { ...now.form, ...pick(now.saved, keys) } : now.saved,
        held: keys
          ? Object.fromEntries(Object.entries(now.held).filter(([key]) => !keys.includes(key as keyof T)))
          : {},
        round: now.round + (keys ? 0 : 1),
      })),
    /** 別の 1 件か新しい 1 件へ移るとき。保存できた値も残さず、読んだ値（新規なら空）に戻す */
    restart: () => setState((now) => ({ ...now, form: now.source, saved: now.source, held: {}, round: now.round + 1 })),
    dirtyIn: (keys: readonly (keyof T)[]) => keys.some((key) => !same(state.form[key], state.saved[key])),
    /** 送って保存できた項目は入れかけでなくする。次に読んだ値がそのまま入る */
    settle: (keys: readonly (keyof T)[]) =>
      setState((now) => ({ ...now, saved: { ...now.saved, ...pick(now.form, keys) } })),
  };
}
