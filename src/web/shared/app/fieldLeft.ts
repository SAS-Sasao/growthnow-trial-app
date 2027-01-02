// 欄を離れたときを知らせる。打つ途中の値では決められないこと（ほかの人の値に合わせたか）に使う
import { useEffect, useRef } from "react";

export function useFieldLeft(left: () => void): void {
  const latest = useRef(left);
  latest.current = left;
  useEffect(() => {
    // ほかのアプリへ移っただけのときは、欄を離れたと数えない
    const leave = () => {
      if (document.hasFocus()) latest.current();
    };
    document.addEventListener("focusout", leave);
    return () => document.removeEventListener("focusout", leave);
  }, []);
}
