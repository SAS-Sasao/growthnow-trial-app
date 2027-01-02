// SC-31 パスワード再設定。申込と、メールのリンク（token）から新しいパスワードを決めるのを 1 つの画面で行う
import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { message } from "../messages";
import { useSubmitOnce } from "../parts/Concurrency";
import { EntryForm } from "../parts/EntryForm";
import { PasswordField, TextField } from "../parts/Fields";
import { Message } from "../parts/Message";
import { SelfEntryPage } from "../patterns/forms";
import { NO_REPLY, NO_REPLY_PASSWORD } from "../screen/WaitLimit";
import { ApiError, request } from "./api";
import { useFailure, type ScreenText } from "./failure";
import { useNotify } from "./notify";
import { PASSWORD_HINT, PASSWORD_MISMATCH, PASSWORD_POLICY } from "./passwordTexts";

const SENT: ScreenText = {
  kind: "情報",
  text: "登録のあるログイン ID には、再設定の案内をメールで送りました。メールのリンクは 30 分以内に 1 回だけ使えます",
};
const DONE = { kind: "完了", text: "新しいパスワードを設定しました。ログインし直してください" } as const;
const EXPIRED: ScreenText = {
  kind: "エラー",
  text: "このリンクは期限が切れたか、もう使われています。もう一度申し込んでください",
};

export function PasswordResetScreen({ audience }: { audience: string }) {
  const navigate = useNavigate();
  const notify = useNotify();
  const failure = useFailure();
  // 送るたびに数を変え、パスワードの欄を伏せ字に戻す
  const [sent, setSent] = useState(0);
  const [params, setParams] = useSearchParams();
  // リンクの token は画面の状態に移し、アドレスの欄と履歴には残さない
  const linked = params.get("token");
  const [token, setToken] = useState(linked);
  if (linked && linked !== token) setToken(linked);
  useEffect(() => {
    if (linked) setParams({}, { replace: true });
  }, [linked, setParams]);
  const [loginId, setLoginId] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  /** 設定できて欄を空に戻した回数。触っていない扱いに戻し、必須の誤りを出さない */
  const [cleared, setCleared] = useState(0);
  const [showErrors, setShowErrors] = useState(false);
  const [policyError, setPolicyError] = useState(false);
  const [mismatch, setMismatch] = useState(false);
  const [result, setResult] = useState<ScreenText | null>(null);

  // 失敗は窓で出し、閉じたら直す欄へ戻る
  const refuse = (text: ScreenText, returnTo?: string) => notify({ kind: "エラー", text: text.text, returnTo });
  const failed = (error: unknown) => {
    const code = error instanceof ApiError ? error.code : "INTERNAL_ERROR";
    if (code === "PASSWORD_POLICY_VIOLATION") {
      setPolicyError(true);
      notify({ kind: "エラー", text: PASSWORD_POLICY, returnTo: "新しいパスワード" });
    } else if (code === "RESET_TOKEN_INVALID") {
      refuse(EXPIRED, "ログイン ID");
      setPassword("");
      setConfirm("");
      setShowErrors(false);
      setToken(null);
    } else if (code === "VALIDATION_ERROR") refuse(message("MSG-C09"));
    else if (code === "OPERATION_LOG_FAILED") refuse(message("MSG-C07"));
    else if (code === NO_REPLY && token) refuse({ kind: "エラー", text: NO_REPLY_PASSWORD });
    else refuse(message("MSG-C17"));
  };

  const apply = useSubmitOnce(async () => {
    setShowErrors(true);
    if (!loginId) return failure.invalid();
    setResult(null);
    try {
      await request("/api/auth/password-reset", { method: "POST", body: { login_id: loginId } });
      setResult(SENT);
    } catch (error) {
      failed(error);
    }
  });

  const set = useSubmitOnce(async () => {
    setShowErrors(true);
    setPolicyError(false);
    setMismatch(false);
    setSent((n) => n + 1);
    if (!password || !confirm) return failure.invalid();
    if (password !== confirm) {
      setMismatch(true);
      return failure.invalid();
    }
    setResult(null);
    try {
      await request("/api/auth/password-reset/confirm", { method: "POST", body: { token, new_password: password } });
      setPassword("");
      setConfirm("");
      setCleared((n) => n + 1);
      setShowErrors(false);
      // 完了の窓を閉じると、ログインの画面へ移る（SC-31）
      notify({ ...DONE, onClose: () => navigate("/login") });
    } catch (error) {
      failed(error);
    }
  });

  const run = () => void (token ? set.submit() : apply.submit());

  return (
    <SelfEntryPage
      anonymous
      title="パスワード再設定"
      actions={[{ id: "back", kind: "back", label: "ログインに戻る", onClick: () => navigate("/login") }]}
      sections={
        // ボタンは箱の中だけに置く（SC-31）
        <EntryForm
          label={token ? "新しいパスワード" : "再設定の申込"}
          onSubmit={run}
          heading={
            <>
              <h2>{token ? "新しいパスワード" : "再設定の申込"}</h2>
              <p>販売管理（{audience}）</p>
            </>
          }
          notice={result && <Message key={result.text} kind={result.kind} text={result.text} />}
          actions={
            <button type="submit" data-variant="primary" aria-disabled={apply.busy || set.busy}>
              {token ? "パスワードを設定" : "再設定を申し込む"}
            </button>
          }
        >
          {token ? (
            <>
              <PasswordField
                label="新しいパスワード"
                value={password}
                onChange={setPassword}
                required
                showErrors={showErrors}
                error={policyError ? PASSWORD_POLICY : undefined}
                autoComplete="new-password"
                resetKey={cleared}
                sendKey={sent}
                hint={PASSWORD_HINT}
              />
              <PasswordField
                label="新しいパスワード（確認用）"
                value={confirm}
                onChange={setConfirm}
                required
                showErrors={showErrors}
                error={mismatch ? PASSWORD_MISMATCH : undefined}
                autoComplete="new-password"
                resetKey={cleared}
                sendKey={sent}
              />
            </>
          ) : (
            <TextField
              label="ログイン ID"
              value={loginId}
              onChange={setLoginId}
              required
              showErrors={showErrors}
              autoComplete="username"
              code
              size={32}
              hint="登録したメールアドレスへ、再設定の案内を送ります。"
            />
          )}
        </EntryForm>
      }
    />
  );
}
