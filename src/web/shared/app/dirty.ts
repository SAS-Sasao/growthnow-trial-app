// 入れかけの値があるか（道筋ごと）。ヘルプの画面がメニューへ戻るときに確かめる。
// 画面を隠している間も覚えておくので、後始末では消さない
import { useEffect } from "react";
import { useLocation } from "react-router";
import { onClearRetainedState } from "../parts/retained";

const dirty = new Map<string, boolean>();
onClearRetainedState(() => dirty.clear());

export function useDirty(value: boolean): void {
  const { pathname } = useLocation();
  useEffect(() => {
    dirty.set(pathname, value);
  }, [pathname, value]);
}

export function isDirty(pathname: string): boolean {
  return dirty.get(pathname) === true;
}
