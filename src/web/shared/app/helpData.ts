// ヘルプ（API-112）の読み込みと、前に読んだ値。止まっているときの案内は前の値を使う
import { request } from "./api";
import type { Help } from "./types";

let cached: Help | null = null;

export function cachedHelp(): Help | null {
  return cached;
}

export async function loadHelp(): Promise<Help> {
  cached = await request<Help>("/api/help");
  return cached;
}
