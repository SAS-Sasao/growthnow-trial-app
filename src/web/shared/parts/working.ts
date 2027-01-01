// PA-15 サーバーの返事を待つ間、入力の欄を直せなくする。画面の型（PageFrame）が配り、欄の部品が受ける。
// 押せなくする（disabled）と選んでいる欄が外れるので、読むだけにして、見た目と選んでいる欄は変えない
import { createContext, useContext, type KeyboardEvent, type MouseEvent } from "react";

/** reading は別の 1 件を読んでいる間（ほかの行は選び直せる）、busy は操作の途中 */
export type Working = "" | "reading" | "busy";

export const WorkingContext = createContext<Working>("");

/** 文字を打つ欄 */
const TYPED = { readOnly: true, "data-working": "" } as const;
/** 選ぶ欄とチェック。readonly が効かないので、読み上げに伝え、変える動きは部品が止める */
const CHOSEN = { "aria-readonly": true, "data-working": "" } as const;

/** 選ぶ欄の中身を変えるか、選択肢を開くキー */
const changes = (e: KeyboardEvent) => e.key.length === 1 || e.key.startsWith("Arrow");

export function useWorking() {
  const now = useContext(WorkingContext);
  const working = now !== "";
  return {
    /** 欄を直せない */
    working,
    /** 一覧の行も選べない */
    busy: now === "busy",
    typed: working ? TYPED : undefined,
    chosen: working ? CHOSEN : undefined,
    /** 選ぶ欄の選択肢を開かせない */
    closed: working
      ? {
          onMouseDown: (e: MouseEvent) => e.preventDefault(),
          onKeyDown: (e: KeyboardEvent) => {
            if (changes(e)) e.preventDefault();
          },
        }
      : undefined,
  };
}
