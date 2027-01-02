// SC-11 ログイン。手元の代わりの部品ではログイン ID とパスワードをこの画面で受け、本番は認証の基盤の画面へ送る
import { useEffect, useState, type ReactNode } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { message } from "../messages";
import { of as returnOf } from "../screen/ReturnTarget";
import { useSubmitOnce } from "../parts/Concurrency";
import { EntryForm } from "../parts/EntryForm";
import { PasswordField, TextField } from "../parts/Fields";
import { Message } from "../parts/Message";
import { LoginPage } from "../patterns/forms";
import { ApiError, request } from "./api";
import { useFailure, type ScreenText } from "./failure";
import { useNotify } from "./notify";
import { useSession } from "./session";
import type { LocalLoginResult } from "./types";

// 認証が手元の代わりの部品か。API の定義に見分ける口が無いので、ビルドの指定で決める（指定が無ければ開発のサーバは代わりの部品）
const LOCAL_AUTH = (import.meta.env.VITE_AUTH_MODE ?? (import.meta.env.DEV ? "stub" : "cognito")) === "stub";

const REASONS: Readonly<Record<string, ScreenText>> = {
  LOGIN_FAILED: { kind: "エラー", text: "ログインできませんでした。もう一度お試しください" },
  ACCOUNT_SUSPENDED: {
    kind: "エラー",
    text: "この利用者は止まっています。社内の方は情報システム部へ、医療機関の方は担当の営業へご連絡ください",
  },
  ACCOUNT_LOCKED: {
    kind: "エラー",
    text: "続けてログインに失敗したため、15 分間ログインできません。時間をおくか、社内の方は情報システム部へ、医療機関の方は担当の営業へご連絡ください",
  },
  PASSWORD_LOCKED: {
    kind: "エラー",
    text: "今のパスワードを続けて間違えたため、15 分間ログインできません。時間をおくか、社内の方は情報システム部へ、医療機関の方は担当の営業へご連絡ください",
  },
  UNAUTHENTICATED: message("MSG-C06"),
  OPERATION_LOG_FAILED: message("MSG-C07"),
  PASSWORD_CHANGE_REQUIRED: message("MSG-C19"),
  LOGGED_OUT: { kind: "完了", text: "ログアウトしました" },
};

export function LoginScreen({ audience }: { audience: string }) {
  const { side, refresh } = useSession();
  const navigate = useNavigate();
  const notify = useNotify();
  const failure = useFailure();
  const [params] = useSearchParams();
  const [loginId, setLoginId] = useState("");
  const [password, setPassword] = useState("");
  const [showErrors, setShowErrors] = useState(false);
  const [failures, setFailures] = useState(0);
  const [result, setResult] = useState<ScreenText | null>(null);

  // 失敗の理由は窓で出し、閉じた後も次にログインを押すまで同じ文を箱の中に残す（SC-11）
  const refuse = (code: string, text: ScreenText) => {
    const kind = text.kind === "注意" ? "注意" : "エラー";
    const returnTo = returnOf({ kind, screen: "SC-11", code }).to ?? undefined;
    notify({ kind, text: text.text, returnTo, onClose: () => setResult(text) });
  };

  // 送るたびに数を変え、パスワードの欄を伏せ字に戻す（PA-26）
  const [sent, setSent] = useState(0);

  const { submit, busy } = useSubmitOnce(async () => {
    if (!LOCAL_AUTH) {
      window.location.assign(`/api/${side}/auth/login`);
      return;
    }
    setShowErrors(true);
    setResult(null);
    if (!loginId || !password) return failure.invalid();
    setSent((n) => n + 1);
    try {
      const { redirect_to } = await request<LocalLoginResult>("/api/auth/local/login", {
        method: "POST",
        body: { login_id: loginId, password },
      });
      // 同じホストの相対の道筋だけへ進む
      const to = /^\/(?!\/)/.test(redirect_to) ? redirect_to : "/menu";
      if (await refresh()) navigate(to, { replace: true });
      else refuse("LOGIN_FAILED", REASONS.LOGIN_FAILED);
    } catch (error) {
      const code = error instanceof ApiError ? error.code : "";
      setPassword("");
      setShowErrors(false);
      setFailures((n) => n + 1);
      refuse(code, REASONS[code] ?? (code === "VALIDATION_ERROR" ? message("MSG-C09") : message("MSG-C17")));
    }
  });

  const reason = params.get("reason");
  const back = reason ? (REASONS[reason] ?? REASONS.LOGIN_FAILED) : null;
  useEffect(() => {
    // 期限切れと失敗の理由は窓で知らせ、閉じた後も同じ文を区画に残す（PA-07・SC-11）
    if (back?.kind === "注意" || back?.kind === "エラー") {
      notify({
        kind: back.kind,
        id: reason === "UNAUTHENTICATED" ? "MSG-C06" : undefined,
        text: back.text,
        returnTo: "ログイン ID",
      });
    }
  }, [reason, back, notify]);
  const shown = result ?? back;
  let notice: ReactNode = null;
  if (shown) notice = <Message key={shown.text} kind={shown.kind} text={shown.text} />;

  return (
    <LoginPage
      title="ログイン"
      entry={
        <EntryForm
          label="ログイン"
          onSubmit={() => void submit()}
          heading={
            <>
              <h1>ログイン</h1>
              <p>販売管理（{audience}）</p>
            </>
          }
          result={notice}
          actions={
            <>
              <button type="submit" data-variant="primary" aria-disabled={busy}>
                ログイン
              </button>
              <Link to="/password-reset">パスワードを忘れた方</Link>
            </>
          }
          note="利用時間は平日 7〜22 時・土曜 8〜17 時です。時間の外も開けますが、止まることがあります。"
        >
          {LOCAL_AUTH && (
            <>
              <TextField
                label="ログイン ID"
                value={loginId}
                onChange={setLoginId}
                required
                showErrors={showErrors}
                autoComplete="username"
                code
                size={32}
              />
              <PasswordField
                label="パスワード"
                value={password}
                onChange={setPassword}
                required
                showErrors={showErrors}
                resetKey={failures}
                sendKey={sent}
                autoComplete="current-password"
                hint="案内された認証コードか、決めたパスワード"
              />
            </>
          )}
        </EntryForm>
      }
    />
  );
}
