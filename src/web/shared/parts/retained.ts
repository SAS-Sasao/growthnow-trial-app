// 画面を移っても残す条件（検索条件など）。このモジュールの中（メモリ）だけに持ち、ブラウザの保存場所には書かない
import { useCallback, useState } from "react";

const retained = new Map<string, unknown>();
/** 保持している条件の持ち主。ログインの前は null */
let owner: string | null = null;
/** 捨てた回数。捨てる前からある画面が遅れて書いても残さない */
let generation = 0;

/** 条件のほかに、利用者ごとに覚えるもの（読んだヘルプ・入れかけの印）を捨てる口 */
const forgets = new Set<() => void>();

export function onClearRetainedState(forget: () => void): void {
  forgets.add(forget);
}

/** 捨てた回数。遅れて届いた応答を、捨てた後に覚えないために比べる */
export function retainedGeneration(): number {
  return generation;
}

/**
 * 残した条件をすべて捨てる。ログアウト・ログインの期限切れ・利用者の交代のときに必ず呼ぶ
 * （共有の端末で、前の人の条件が次の人に出ないようにする）
 */
export function clearRetainedState(): void {
  retained.clear();
  generation += 1;
  forgets.forEach((forget) => forget());
}

/** ShellProvider が、付いたときと利用者が替わったときに呼ぶ。持ち主がいて別の利用者になれば捨てる */
export function claimRetainedState(userId: string | null): void {
  if (owner === userId) return;
  if (owner !== null) clearRetainedState();
  owner = userId;
}

/** 画面を戻ったときも条件を残す（画面の中の移動の間）。key は画面ごとに変える */
export function useRetainedState<T>(key: string, defaults: T): [T, (value: T) => void, () => void] {
  const [born] = useState(() => generation);
  const [value, setValue] = useState<T>(() => (retained.has(key) ? (retained.get(key) as T) : defaults));
  const set = useCallback(
    (next: T) => {
      if (born === generation) retained.set(key, next);
      setValue(next);
    },
    [born, key],
  );
  const reset = () => {
    if (born === generation) retained.delete(key);
    setValue(defaults);
  };
  return [value, set, reset];
}
