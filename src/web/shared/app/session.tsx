// ログインしている人を画面より上で 1 回だけ持つ。画面の出し分けは /me の screens だけで決める（役割の表は持たない）
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ApiError, request, setApiHandlers, type Side } from "./api";
import type { Me } from "./types";

/** ログインしていない理由。ログインの画面の案内の印にする */
export type EndReason = "UNAUTHENTICATED" | "LOGGED_OUT" | "PASSWORD_LOCKED";

export type SessionState =
  | { status: "loading" }
  | { status: "anonymous"; reason?: EndReason }
  /** 読めない。signedIn はログインしていた人か（エラー案内の出し分け） */
  | { status: "failed"; signedIn: boolean }
  | { status: "authed"; me: Me };

export interface Session {
  side: Side;
  state: SessionState;
  /** /me を読み直す。読めたら true */
  refresh: () => Promise<boolean>;
  logout: () => Promise<void>;
  end: (reason: EndReason) => void;
}

const SessionContext = createContext<Session | null>(null);

// ログインしたことがあるかの印だけを置く（人の情報は置かない）。期限切れと「まだログインしていない」を分けるため
const SIGNED_IN = "signed-in";

export function SessionProvider({ side, children }: { side: Side; children: ReactNode }) {
  const [state, setState] = useState<SessionState>({ status: "loading" });
  const started = useRef(false);

  const end = useCallback((reason: EndReason) => {
    sessionStorage.removeItem(SIGNED_IN);
    setState({ status: "anonymous", reason });
  }, []);

  const refresh = useCallback(async () => {
    try {
      const me = await request<Me>(`/api/${side}/me`, { quiet: true });
      sessionStorage.setItem(SIGNED_IN, "1");
      setState({ status: "authed", me });
      return true;
    } catch (error) {
      if (error instanceof ApiError && (error.status === 401 || error.status === 403)) {
        const expired = sessionStorage.getItem(SIGNED_IN) !== null;
        sessionStorage.removeItem(SIGNED_IN);
        setState({ status: "anonymous", reason: expired ? "UNAUTHENTICATED" : undefined });
      } else setState({ status: "failed", signedIn: sessionStorage.getItem(SIGNED_IN) !== null });
      return false;
    }
  }, [side]);

  const logout = useCallback(async () => {
    try {
      await request(`/api/${side}/auth/logout`, { method: "POST", body: { reason: "操作" }, quiet: true });
    } catch (error) {
      // もう切れているときは、ログアウトできたのと同じに扱う
      if (!(error instanceof ApiError) || error.status !== 401) throw error;
    }
    end("LOGGED_OUT");
  }, [side, end]);

  useEffect(() => {
    setApiHandlers({
      onUnauthenticated: () => end("UNAUTHENTICATED"),
      onPasswordChangeRequired: () =>
        setState((current) =>
          current.status === "authed" && !current.me.password_change_required
            ? { status: "authed", me: { ...current.me, password_change_required: true } }
            : current,
        ),
    });
    return () => setApiHandlers(null);
  }, [end]);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void refresh();
  }, [refresh]);

  const value = useMemo(() => ({ side, state, refresh, logout, end }), [side, state, refresh, logout, end]);
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): Session {
  const session = useContext(SessionContext);
  if (!session) throw new Error("SessionProvider の外では使えない");
  return session;
}

/** ログインした後の画面で使う */
export function useMe(): Me {
  const { state } = useSession();
  if (state.status !== "authed") throw new Error("ログインの前の画面では使えない");
  return state.me;
}
