// SC-14・SC-15 メニューの共通の形。見出しに、セッションの期限とログアウトを足す
import { useEffect, useRef, useState, type ReactNode } from "react";
import { formatDateTime } from "../format";
import { Message } from "../parts/Message";
import { messageFromError } from "../messages";
import { MenuPage } from "../patterns/forms";
import { useMe, useSession } from "./session";

export function MenuScreen({ notices }: { notices?: ReactNode }) {
  const { side, logout, refresh } = useSession();
  const me = useMe();
  const [failed, setFailed] = useState<unknown>(null);
  const failure = failed ? messageFromError(failed) : null;
  const opened = useRef(false);

  // 画面を開くたびに読み直す（API-080・084。期限と使える画面は操作のたびに変わる）
  useEffect(() => {
    if (opened.current) return;
    opened.current = true;
    void refresh();
  }, [refresh]);

  return (
    <MenuPage
      title={side === "internal" ? "メニュー（社内）" : "メニュー（医療機関向け）"}
      notices={notices}
      alerts={failure && <Message kind={failure.kind} text={failure.text} />}
      headerTools={
        <>
          {me.session_expires_at && <span>セッションの期限 {formatDateTime(me.session_expires_at)}</span>}
          <button type="button" onClick={() => logout().catch(setFailed)}>
            ログアウト
          </button>
        </>
      }
    />
  );
}
