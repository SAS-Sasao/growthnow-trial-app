// ヘルプ（API-112）の読み込みと、前に読んだ値。止まっているときの案内は前の値を使う
import { onClearRetainedState, retainedGeneration } from "../parts/retained";
import { request } from "./api";
import type { Help } from "./types";

let cached: Help | null = null;
// 使える画面の一覧は利用者ごとに違うので、条件と同じ決まりで捨てる
onClearRetainedState(() => {
  cached = null;
});

export function cachedHelp(): Help | null {
  return cached;
}

export async function loadHelp(): Promise<Help> {
  const asked = retainedGeneration();
  const help = await request<Help>("/api/help");
  if (asked === retainedGeneration()) cached = help;
  return help;
}
