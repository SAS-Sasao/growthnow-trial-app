// 社内向けと医療機関向けで共通の骨組み。道筋・ログインの確認・使える画面の出し分け・ヘルプの重ね方
import { Activity, Suspense, type ComponentType, type LazyExoticComponent, type ReactNode } from "react";
import {
  BrowserRouter,
  Link,
  Navigate,
  Route,
  Routes,
  useLocation,
  useSearchParams,
  type Location,
} from "react-router";
import { AppShell } from "../parts/AppShell";
import styles from "./AppRoot.module.css";
import { TableSkeleton } from "../parts/Loading";
import { ShellProvider } from "../parts/ShellProvider";
import type { Side } from "./api";
import { ErrorGuide } from "./ErrorGuide";
import type { GuideKind } from "./failure";
import { HelpScreen } from "./HelpScreen";
import { LoginScreen } from "./Login";
import { NotifyProvider } from "./notify";
import { PasswordChangeScreen } from "./PasswordChange";
import { PasswordResetScreen } from "./PasswordReset";
import { screenOf, screenPath } from "./paths";
import { roleNames } from "./roles";
import { SessionProvider, useSession } from "./session";

export interface MenuDefinition {
  label: string;
  items: readonly { screenId: string; label: string }[];
}

export interface AppRootProps {
  side: Side;
  /** 社内向け・医療機関向け */
  audience: string;
  menu: readonly MenuDefinition[];
  menuScreen: ReactNode;
  /** その側だけの画面 */
  screens?: readonly { screenId: string; element: ReactNode }[];
  /** 部品の見本（開発のサーバだけ） */
  catalog?: LazyExoticComponent<ComponentType> | null;
}

/** ログインした人だけが開ける画面。screenId があれば、使える画面（/me の screens）にあるときだけ開く */
function Guarded({ screenId, children }: { screenId?: string; children: ReactNode }) {
  const { state } = useSession();
  const { pathname } = useLocation();
  if (state.status === "loading") {
    return (
      <AppShell title="読み込み中" anonymous>
        <TableSkeleton />
      </AppShell>
    );
  }
  if (state.status === "failed") return <ErrorGuide kind="stopped" />;
  if (state.status === "anonymous") {
    return <Navigate to={state.reason ? `/login?reason=${state.reason}` : "/login"} replace />;
  }
  if (state.me.password_change_required && pathname !== "/password" && pathname !== "/help") {
    return <Navigate to="/password" replace />;
  }
  if (screenId && !state.me.screens.includes(screenId)) return <ErrorGuide kind="forbidden" />;
  return <>{children}</>;
}

/** 無い道筋と、まだ作っていない画面 */
function Missing({ side }: { side: Side }) {
  const { state } = useSession();
  const { pathname } = useLocation();
  const screenId = screenOf(pathname, side);
  const allowed = state.status !== "authed" || !screenId || state.me.screens.includes(screenId);
  // ログインしていない人がどの画面でもない道筋を開いたら、ログインへ送らずに案内を出す（SC-33）。ログアウトと期限切れは理由があるのでログインへ
  if (state.status === "anonymous" && !state.reason && !screenId) return <ErrorGuide key={pathname} kind="notfound" />;
  return (
    <Guarded>
      <ErrorGuide key={pathname} kind={allowed ? "notfound" : "forbidden"} />
    </Guarded>
  );
}

function DirectGuide() {
  const [params] = useSearchParams();
  const reason = params.get("reason");
  const kind: GuideKind = reason === "FORBIDDEN" ? "forbidden" : reason === "NOT_FOUND" ? "notfound" : "stopped";
  return <ErrorGuide kind={kind} />;
}

function Screens({ side, audience, menuScreen, screens = [], catalog }: AppRootProps) {
  const location = useLocation();
  const { state } = useSession();
  // ヘルプを画面から開いたときは、元の画面を隠して残し（入力が消えない）、その上にヘルプを出す
  const from = location.pathname === "/help" ? (location.state as { from?: Location } | null)?.from : undefined;
  const routes = (
    <Routes location={from ?? location}>
      <Route path="/" element={<Navigate to="/menu" replace />} />
      <Route path="/login" element={<LoginScreen audience={audience} />} />
      <Route path="/password-reset" element={<PasswordResetScreen audience={audience} />} />
      <Route path="/error" element={<DirectGuide />} />
      <Route path="/menu" element={<Guarded>{menuScreen}</Guarded>} />
      <Route
        path="/password"
        element={
          <Guarded>
            <PasswordChangeScreen />
          </Guarded>
        }
      />
      <Route
        path="/help"
        element={
          <Guarded>
            <HelpScreen />
          </Guarded>
        }
      />
      {screens.map(({ screenId, element }) => (
        <Route key={screenId} path={screenPath(screenId)} element={<Guarded screenId={screenId}>{element}</Guarded>} />
      ))}
      <Route path="*" element={<Missing side={side} />} />
    </Routes>
  );
  return (
    <>
      <Activity mode={from ? "hidden" : "visible"}>{routes}</Activity>
      {from && (
        <Guarded>
          <HelpScreen from={from} />
        </Guarded>
      )}
      {catalog && (state.status === "anonymous" || state.status === "failed") && (
        <nav className={styles.devEntry}>
          <Link to="/catalog">部品の見本</Link>
        </nav>
      )}
    </>
  );
}

/** 見出しとメニューの土台に、ログインしている人と使える画面を渡す */
function Shell(props: AppRootProps) {
  const { state } = useSession();
  const { pathname } = useLocation();
  const me = state.status === "authed" ? state.me : null;
  return (
    <ShellProvider
      user={
        me && {
          id: me.user_id,
          name: me.display_name,
          // 社内は役割、医療機関の担当者は所属の医療機関を出す（SC-14・SC-15 の見出し）
          role: me.institution_name ?? roleNames(me.roles),
          mustChangePassword: me.password_change_required === true,
        }
      }
      passwordChangeTo="/password"
      loginTo="/login"
      screenId={screenOf(pathname, props.side)}
      helpHidden={!me}
      menu={props.menu.map((group) => ({
        label: group.label,
        items: group.items.map((item) => ({
          to: screenPath(item.screenId),
          label: item.label,
          allowed: me?.screens.includes(item.screenId) === true,
        })),
      }))}
    >
      <Screens {...props} />
    </ShellProvider>
  );
}

export function AppRoot(props: AppRootProps) {
  const Catalog = props.catalog;
  return (
    <BrowserRouter>
      <Routes>
        {/* 見本は自分の土台（ShellProvider）を持つので、ログインの確認の外に置く */}
        {Catalog && (
          <Route
            path="/catalog/*"
            element={
              <Suspense>
                <Catalog />
              </Suspense>
            }
          />
        )}
        <Route
          path="*"
          element={
            <NotifyProvider>
              <SessionProvider side={props.side}>
                <Shell {...props} />
              </SessionProvider>
            </NotifyProvider>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}
