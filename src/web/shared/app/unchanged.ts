// 何も直していない保存は送らず、下の帯で知らせる（窓は出さない）。送ると、中身が同じでも版が進み、操作記録に空の変更が残る。
// 使うのは、保存の結果が値の書き換えだけの操作に限る。保存するとサーバーがほかの物も変える操作（状態を戻す・確かめた人や日を書く）は、値が同じでも送る
import { useEffect, useState } from "react";

const UNCHANGED = "変わった所がありません";

/** at は画面の今の様子（直したか・開いているタブや行・処理の途中か）。変わると知らせを消す */
export function useUnchanged(...at: readonly (string | number | boolean | undefined)[]) {
  const [told, setTold] = useState(false);
  const now = at.join("|");
  useEffect(() => setTold(false), [now]);
  return { notice: told ? UNCHANGED : undefined, tell: () => setTold(true) };
}
