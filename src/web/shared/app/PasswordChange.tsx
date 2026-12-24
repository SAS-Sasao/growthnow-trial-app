// SC-32 パスワード変更。仮のパスワードの間はメニューに戻れず、ログインに戻る（ログアウト）だけを出す。
// 仮のパスワードの案内（MSG-C19）は見出しの下に画面の枠が出す
import { useState } from "react";
import { useNavigate } from "react-router";
import { useSubmitOnce } from "../parts/Concurrency";
import { EntryForm } from "../parts/EntryForm";
import { PasswordField } from "../parts/Fields";
import { SelfEntryPage } from "../patterns/forms";
import { ApiError, request } from "./api";
import { useDirty } from "./dirty";
import { ErrorGuide } from "./ErrorGuide";
import { useFailure } from "./failure";
import { useNotify } from "./notify";
import { useMe, useSession } from "./session";

const MISMATCH = "2 つのパスワードが違います。同じものを入れてください";
const CURRENT_WRONG = "今のパスワードが違います。確認して入れ直してください";
const POLICY = "このパスワードは使えません。12〜64 文字で、よく使われるもの・ログイン ID を含むもの・今と同じものを避けてください";

export function PasswordChangeScreen() {
  const { refresh, logout, end } = useSession();
  const me = useMe();
  const navigate = useNavigate();
  const notify = useNotify();
  const failure = useFailure();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [showErrors, setShowErrors] = useState(false);
  const [wrong, setWrong] = useState<"current" | "policy" | "mismatch" | null>(null);
  const restricted = me.password_change_required === true;
  useDirty(current !== "" || next !== "" || confirm !== "");

  const { submit, busy } = useSubmitOnce(async () => {
    setShowErrors(true);
    setWrong(null);
    failure.clear();
    if (!current || !next || !confirm) return;
    if (next !== confirm) {
      setWrong("mismatch");
      return;
    }
    try {
      await request("/api/auth/password", { method: "POST", body: { current_password: current, new_password: next } });
    } catch (error) {
      const code = error instanceof ApiError ? error.code : "";
      if (code === "CURRENT_PASSWORD_MISMATCH") setWrong("current");
      else if (code === "PASSWORD_POLICY_VIOLATION") setWrong("policy");
      else if (code === "ACCOUNT_LOCKED") end("PASSWORD_LOCKED");
      else failure.report(error);
      return;
    }
    // 仮のパスワードの印が外れたのを読み直してから進む
    await refresh();
    notify({ kind: "完了", text: "パスワードを変更しました。ほかの端末のログインは切れます" });
    navigate("/menu");
  });

  const leave = () => {
    logout().catch((error: unknown) => failure.report(error));
  };

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  return (
    <SelfEntryPage
      title="パスワード変更"
      alerts={failure.notice(() => failure.clear())}
      actions={[
        { id: "change", kind: "primary", label: "パスワードを変更", onClick: () => void submit(), busy },
        restricted
          ? { id: "logout", kind: "back", label: "ログインに戻る", onClick: leave }
          : { id: "menu", kind: "back", label: "メニューに戻る", onClick: () => navigate("/menu") },
      ]}
      sections={
        <EntryForm label="パスワード" onSubmit={() => void submit()}>
          <PasswordField
            label="今のパスワード"
            value={current}
            onChange={setCurrent}
            required
            showErrors={showErrors}
            error={wrong === "current" ? CURRENT_WRONG : undefined}
            autoComplete="current-password"
          />
          <PasswordField
            label="新しいパスワード"
            value={next}
            onChange={setNext}
            required
            showErrors={showErrors}
            error={wrong === "policy" ? POLICY : undefined}
            autoComplete="new-password"
            hint="12〜64 文字"
          />
          <PasswordField
            label="新しいパスワード（確認用）"
            value={confirm}
            onChange={setConfirm}
            required
            showErrors={showErrors}
            error={wrong === "mismatch" ? MISMATCH : undefined}
            autoComplete="new-password"
          />
        </EntryForm>
      }
    />
  );
}
