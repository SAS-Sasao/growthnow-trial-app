// PA-12 権限での出し分け。使えない操作は出さない。権限の確認は API の側でも行う
import type { ReactNode } from "react";

export function Permitted({ allowed, children }: { allowed: boolean; children: ReactNode }) {
  return allowed ? <>{children}</> : null;
}
