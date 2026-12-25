// SC-31 パスワード再設定。申込と、メールのリンク（token）から新しいパスワードを決めるのを 1 つの画面で行う
import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { message } from "../messages";
import { useSubmitOnce } from "../parts/Concurrency";
import { EntryForm } from "../parts/EntryForm";
import { PasswordField, TextField } from "../parts/Fields";
import { Message } from "../parts/Message";
import { SelfEntryPage } from "../patterns/forms";
import { ApiError, request } from "./api";
import type { ScreenText } from "./failure";
import { PASSWORD_HINT, PASSWORD_MISMATCH, PASSWORD_POLICY } from "./passwordTexts";

const SENT: ScreenText = {
  kind: "情報",
  text: "登録のあるログイン ID には、再設定の案内をメールで送りました。メールのリンクは 30 分以内に 1 回だけ使えます",
};
const DONE: ScreenText = { kind: "完了", text: "新しいパスワードを設定しました。ログインし直してください" };
const EXPIRED: ScreenText = { kind: "エラー", text: "このリンクは期限が切れたか、もう使われています。もう一度申し込んでください" };

export function PasswordResetScreen({ audience }: { audience: string }) {
  const navigate = useNavigate();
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
  const [showErrors, setShowErrors] = useState(false);
  const [policyError, setPolicyError] = useState(false);
  const [mismatch, setMismatch] = useState(false);
  const [result, setResult] = useState<ScreenText | null>(null);
  const done = result === DONE;

  const failed = (error: unknown) => {
    const code = error instanceof ApiError ? error.code : "INTERNAL_ERROR";
    if (code === "PASSWORD_POLICY_VIOLATION") setPolicyError(true);
    else if (code === "RESET_TOKEN_INVALID") {
      setResult(EXPIRED);
      setPassword("");
      setConfirm("");
      setShowErrors(false);
      setToken(null);
    } else if (code === "VALIDATION_ERROR") setResult(message("MSG-C09"));
    else if (code === "OPERATION_LOG_FAILED") setResult(message("MSG-C07"));
    else setResult(message("MSG-C17"));
  };

  const apply = useSubmitOnce(async () => {
    setShowErrors(true);
    if (!loginId) return;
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
    if (!password || !confirm) return;
    if (password !== confirm) {
      setMismatch(true);
      return;
    }
    setResult(null);
    try {
      await request("/api/auth/password-reset/confirm", { method: "POST", body: { token, new_password: password } });
      setPassword("");
      setConfirm("");
      setResult(DONE);
    } catch (error) {
      failed(error);
    }
  });

  const run = () => void (token ? set.submit() : apply.submit());

  return (
    <SelfEntryPage
      anonymous
      title="パスワード再設定"
      actions={[
        ...(done
          ? []
          : [
              {
                id: "send",
                kind: "primary" as const,
                label: token ? "パスワードを設定" : "再設定を申し込む",
                onClick: run,
                busy: apply.busy || set.busy,
              },
            ]),
        { id: "back", kind: "back", label: "ログインに戻る", onClick: () => navigate("/login") },
      ]}
      sections={
        done ? null : (
          <EntryForm label={token ? "新しいパスワード" : "再設定の申込"} onSubmit={run} heading={`販売管理（${audience}）`}>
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
                />
              </>
            ) : (
              <TextField label="ログイン ID" value={loginId} onChange={setLoginId} required showErrors={showErrors} autoComplete="username" code size={32} />
            )}
          </EntryForm>
        )
      }
      result={result && <Message key={result.text} kind={result.kind} text={result.text} />}
    />
  );
}
