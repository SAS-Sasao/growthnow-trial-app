// SC-14・SC-15 メニューの共通の形。見出しに、セッションの期限とログアウトを足す
import { useEffect, useRef, useState, type ReactNode } from "react";
import { formatDateTime } from "../format";
import { Message } from "../parts/Message";
import { MenuContext } from "../parts/MenuEntries";
import { messageFromError } from "../messages";
import { MenuPage } from "../patterns/forms";
import { useMe, useSession } from "./session";
import type { MenuDefinition } from "./AppRoot";

export interface MenuScreenProps {
  menu: readonly MenuDefinition[];
  /** 画面の側の登録の一覧（作ってある画面の番号） */
  built: readonly string[];
  notices?: ReactNode;
}

export function MenuScreen({ menu, built, notices }: MenuScreenProps) {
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
    <MenuContext.Provider value={{ menu, screens: me.screens, built, roles: me.roles }}>
      <MenuPage
        title={side === "internal" ? "メニュー（社内）" : "メニュー（医療機関向け）"}
        notices={notices}
        tip="矢印のキーで選ぶ・Enter で開く"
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
    </MenuContext.Provider>
  );
}
