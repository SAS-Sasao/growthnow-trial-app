// 仮のパスワードの間の画面（SC-32）。開けるのはパスワード変更とヘルプ・問合せ窓口だけ
import { useState } from "react";
import { ActionBar } from "../../parts/ActionBar";
import { AppShell } from "../../parts/AppShell";
import { PasswordField } from "../../parts/Fields";
import type { ShellSettings } from "../../parts/ShellProvider";
import styles from "../Catalog.module.css";

export const RESTRICTED: ShellSettings = {
  user: { id: "sample", name: "営業事務 A", role: "営業事務", mustChangePassword: true },
  passwordChangeTo: "/catalog/state-first-password",
  loginTo: "/catalog/pt-10",
  helpTo: "/catalog/state-first-password-help",
};

export function FirstPasswordState() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [again, setAgain] = useState("");
  return (
    <AppShell title="パスワード変更">
      <div className={styles.section}>
        <PasswordField
          label="今のパスワード"
          required
          autoComplete="current-password"
          value={current}
          onChange={setCurrent}
        />
        <PasswordField
          label="新しいパスワード"
          required
          hint="12〜64 文字"
          autoComplete="new-password"
          value={next}
          onChange={setNext}
        />
        <PasswordField
          label="新しいパスワード（確認用）"
          required
          autoComplete="new-password"
          value={again}
          onChange={setAgain}
        />
      </div>
      <ActionBar
        actions={[
          { id: "change", kind: "primary", label: "パスワードを変更", onClick: () => {} },
          { id: "logout", kind: "back", label: "ログインに戻る", onClick: () => window.history.back() },
        ]}
      />
    </AppShell>
  );
}

export function FirstPasswordHelp() {
  return (
    <AppShell title="ヘルプ・問合せ窓口">
      <p>問合せ窓口: 営業日の 9 時から 17 時まで</p>
    </AppShell>
  );
}

/** ほかの画面を開こうとした形。パスワード変更へ移る */
export function FirstPasswordOther() {
  return (
    <AppShell title="受注検索・一覧">
      <p>仮のパスワードの間は、この画面を開けません。</p>
    </AppShell>
  );
}
