// 画面の道筋。社内向けと医療機関向けで同じ名前。まだ作っていない画面は番号の小文字の道筋
const BUILT: Readonly<Record<string, string>> = {
  "SC-11": "/login",
  "SC-14": "/menu",
  "SC-15": "/menu",
  "SC-22": "/users",
  "SC-23": "/operation-logs",
  "SC-31": "/password-reset",
  "SC-32": "/password",
  "SC-33": "/error",
  "SC-34": "/help",
};

export function screenPath(screenId: string): string {
  return BUILT[screenId] ?? `/${screenId.toLowerCase()}`;
}

/** 道筋から画面の番号。画面の番号の無い道筋は undefined */
export function screenOf(path: string, side: "internal" | "portal"): string | undefined {
  if (path === "/menu") return side === "internal" ? "SC-14" : "SC-15";
  const found = Object.entries(BUILT).find(([, to]) => to === path)?.[0];
  if (found) return found;
  return /^\/sc-\d+$/.test(path) ? path.slice(1).toUpperCase() : undefined;
}
