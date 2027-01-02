// SC-32 パスワード変更。仮のパスワードの間はメニューに戻れず、ログインに戻る（ログアウト）だけを出す。
// 仮のパスワードの案内（MSG-C19）は、窓を閉じた後も箱の中に残す
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { message } from "../messages";
import { useSubmitOnce } from "../parts/Concurrency";
import { EntryForm } from "../parts/EntryForm";
import { PasswordField } from "../parts/Fields";
import { Message } from "../parts/Message";
import { SelfEntryPage } from "../patterns/forms";
import { NO_REPLY, NO_REPLY_PASSWORD } from "../screen/WaitLimit";
import { ApiError, request } from "./api";
import { useDirty } from "./dirty";
import { ErrorGuide } from "./ErrorGuide";
import { useFailure } from "./failure";
import { useNotify } from "./notify";
import { PASSWORD_HINT, PASSWORD_MISMATCH, PASSWORD_POLICY } from "./passwordTexts";
import { useMe, useSession } from "./session";

const CURRENT_WRONG = "今のパスワードが違います。確認して入れ直してください";

export function PasswordChangeScreen() {
  const { side, refresh, logout, end } = useSession();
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
  const [sent, setSent] = useState(0);

  // 仮のパスワードの案内は注意の窓で出す（閉じた後も、同じ文を箱の中に残す）
  const told = useRef(false);
  useEffect(() => {
    if (!restricted || told.current) return;
    told.current = true;
    notify({ kind: "注意", id: "MSG-C19", text: message("MSG-C19").text, returnTo: "今のパスワード" });
  }, [restricted, notify]);

  const { submit, busy } = useSubmitOnce(async () => {
    setShowErrors(true);
    setWrong(null);
    setSent((n) => n + 1);
    failure.clear();
    if (!current || !next || !confirm) return failure.invalid();
    if (next !== confirm) {
      setWrong("mismatch");
      return failure.invalid();
    }
    try {
      await request("/api/auth/password", { method: "POST", body: { current_password: current, new_password: next } });
    } catch (error) {
      const code = error instanceof ApiError ? error.code : "";
      // 欄の下の文は残し、同じ文を窓でも出して、閉じたら直す欄へ戻る
      const refuse = (field: "current" | "policy", text: string, returnTo: string) => {
        setWrong(field);
        notify({ kind: "エラー", text, returnTo });
      };
      if (code === "CURRENT_PASSWORD_MISMATCH") refuse("current", CURRENT_WRONG, "今のパスワード");
      else if (code === "PASSWORD_POLICY_VIOLATION") refuse("policy", PASSWORD_POLICY, "新しいパスワード");
      else if (code === "ACCOUNT_LOCKED") end("PASSWORD_LOCKED");
      else failure.report(error, { texts: { [NO_REPLY]: { kind: "エラー", text: NO_REPLY_PASSWORD } } });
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
      ownNotice
      alerts={failure.notice(() => failure.clear())}
      actions={[
        { id: "change", kind: "primary", label: "パスワードを変更", short: "変更", onClick: () => void submit(), busy },
        restricted
          ? // 押し間違いでログアウトしないように、戻る（Esc）にはしない（SC-32）
            { id: "logout", kind: "normal", label: "ログインに戻る", onClick: leave }
          : { id: "menu", kind: "back", label: "メニューに戻る", onClick: () => navigate("/menu") },
      ]}
      sections={
        <EntryForm
          label="パスワード"
          onSubmit={() => void submit()}
          heading={
            <>
              <h2>パスワード</h2>
              <p>販売管理（{side === "portal" ? "医療機関向け" : "社内向け"}）</p>
            </>
          }
          notice={restricted && <Message {...message("MSG-C19")} />}
        >
          <PasswordField
            label="今のパスワード"
            value={current}
            onChange={setCurrent}
            required
            showErrors={showErrors}
            error={wrong === "current" ? CURRENT_WRONG : undefined}
            autoComplete="current-password"
            sendKey={sent}
          />
          <PasswordField
            label="新しいパスワード"
            value={next}
            onChange={setNext}
            required
            showErrors={showErrors}
            error={wrong === "policy" ? PASSWORD_POLICY : undefined}
            autoComplete="new-password"
            sendKey={sent}
            hint={PASSWORD_HINT}
          />
          <PasswordField
            label="新しいパスワード（確認用）"
            value={confirm}
            onChange={setConfirm}
            required
            showErrors={showErrors}
            error={wrong === "mismatch" ? PASSWORD_MISMATCH : undefined}
            autoComplete="new-password"
            sendKey={sent}
          />
        </EntryForm>
      }
    />
  );
}
