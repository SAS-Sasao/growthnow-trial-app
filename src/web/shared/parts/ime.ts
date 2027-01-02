// 日本語の変換中かどうかの見分け
import type { KeyboardEvent } from "react";

/** 日本語の変換中の Enter などは、確定・行の追加・検索に使わない */
export function isComposing(event: KeyboardEvent): boolean {
  return event.nativeEvent.isComposing || event.keyCode === 229;
}
