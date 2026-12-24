// 検索条件の保持と、利用者の交代・ログアウト・期限切れでの消去（ShellProvider）
import { useEffect, useState } from "react";
import { message } from "../../messages";
import { TextField } from "../../parts/Fields";
import { Message } from "../../parts/Message";
import { useRetainedState } from "../../parts/SearchPanel";
import { ShellProvider } from "../../parts/ShellProvider";
import styles from "../Catalog.module.css";

function RetainedField() {
  const [value, setValue] = useRetainedState("catalog/state-retained", "");
  return <TextField label="保持する条件" value={value} onChange={setValue} />;
}

export function RetainedState() {
  const [userId, setUserId] = useState("a");
  const [signedIn, setSignedIn] = useState(true);
  const [expired, setExpired] = useState(false);
  const [opened, setOpened] = useState(0);
  const reopen = () => setOpened((n) => n + 1);

  // この見本にはログインし直す先が無いので、1 秒後に期限切れを下げて欄を開き直す
  useEffect(() => {
    if (!expired) return;
    const timer = window.setTimeout(() => {
      setExpired(false);
      reopen();
    }, 1000);
    return () => window.clearTimeout(timer);
  }, [expired]);

  return (
    <ShellProvider
      user={signedIn ? { id: userId, name: `利用者 ${userId}`, role: "営業事務", mustChangePassword: false } : null}
      passwordChangeTo="/catalog/pt-13"
      loginTo="/catalog/pt-10"
      sessionExpired={expired}
    >
      <div className={styles.section}>
        <p>入れた条件は画面を開き直しても残ります。利用者の交代・ログアウト・期限切れでは消えます。</p>
        <p>今の利用者: {signedIn ? `利用者 ${userId}` : "ログインしていません"}</p>
        {expired && <Message {...message("MSG-C06")} />}
        {signedIn ? (
          <>
            <RetainedField key={opened} />
            <div className={styles.row}>
              <button type="button" onClick={reopen}>
                画面を開き直す
              </button>
              <button type="button" onClick={() => setUserId((id) => (id === "a" ? "b" : "a"))}>
                別の利用者に替える
              </button>
              <button type="button" onClick={() => setSignedIn(false)}>
                ログアウトする
              </button>
              <button type="button" onClick={() => setExpired(true)}>
                期限を切らす
              </button>
            </div>
          </>
        ) : (
          <button type="button" onClick={() => setSignedIn(true)}>
            ログインする
          </button>
        )}
      </div>
    </ShellProvider>
  );
}
