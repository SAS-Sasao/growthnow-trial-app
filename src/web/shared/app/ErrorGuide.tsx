// SC-33 エラー案内。何が起きたか・次にすること・問合せの窓口。文言は画面が持つので、API が止まっていても出る
import { useEffect, useState, useSyncExternalStore } from "react";
import { useNavigate } from "react-router";
import { message } from "../messages";
import type { Action } from "../parts/ActionBar";
import { GuidePanel } from "../parts/GuidePanel";
import { NARROW } from "../parts/ShellProvider";
import { GuidePage } from "../patterns/forms";
import type { GuideKind } from "./failure";
import { cachedHelp, loadHelp } from "./helpData";
import { useSession } from "./session";
import type { Help } from "./types";

const SCREEN = "SC-33";
const TITLES: Readonly<Record<GuideKind, string>> = {
  forbidden: "権限がありません",
  notfound: "見つかりません",
  stopped: "システムを利用できません",
};

const STEPS: Readonly<Record<GuideKind, readonly string[]>> = {
  forbidden: [
    "メニューに戻り、使える画面から操作してください。",
    "この画面が必要なときは、問合せの窓口へご連絡ください。",
  ],
  notfound: ["メニューに戻り、探し直してください。"],
  stopped: ["時間をおいて、もう一度操作してください。", "続くときは問合せの窓口へご連絡ください。"],
};

function what(kind: GuideKind): string {
  if (kind === "forbidden") return message("MSG-C05").text;
  if (kind === "stopped") return message("MSG-C17").text;
  return "お探しの画面やデータは見つかりません。メニューに戻ってやり直してください";
}

const watchNarrow = (changed: () => void) => {
  const query = window.matchMedia(NARROW);
  query.addEventListener("change", changed);
  return () => query.removeEventListener("change", changed);
};

export function ErrorGuide({ kind }: { kind: GuideKind }) {
  const navigate = useNavigate();
  const { side, state, refresh } = useSession();
  const narrow = useSyncExternalStore(watchNarrow, () => window.matchMedia(NARROW).matches);
  const failed = state.status === "failed";
  const signedIn = state.status === "authed" || (state.status === "failed" && state.signedIn);
  const [help, setHelp] = useState<Help | null>(cachedHelp);

  useEffect(() => {
    // 窓口は前に読んだ値が無ければ読む。読めないときは入口の案内だけにする
    if (!signedIn || cachedHelp()) return;
    loadHelp().then(setHelp, () => {});
  }, [signedIn]);

  // ログインの前は、窓口を文で案内する（SC-33）
  const contact = !signedIn
    ? "社内の方は情報システム部へ、医療機関の方は担当の営業へご連絡ください"
    : help
      ? `電話 ${help.contact.phone_no}　メール ${help.contact.email}　受付 ${help.contact.hours}`
      : "問合せの窓口は、ヘルプ・問合せ窓口でご確認ください。";

  const toMenu = async () => {
    // ログインの確認で止まっていたときは、読み直せてから進む
    if (!failed || (await refresh())) navigate("/menu");
  };
  const toLogin = () => navigate("/login");

  // キーの帯がある画面（社内向けの広い幅）では F1 がヘルプを開くので、ボタンは置かない
  const keyBar = side === "internal" && !narrow && state.status === "authed";
  const actions: Action[] = [];
  if (signedIn) {
    actions.push({ id: "menu", kind: "back", label: "メニューに戻る", onClick: () => void toMenu() });
    if (!keyBar)
      actions.push({
        id: "help",
        kind: "normal",
        label: "ヘルプ・問合せ窓口",
        onClick: () => navigate("/help", { state: { back: true, screen: SCREEN } }),
      });
  } else {
    // 上の帯でなく下の帯に置き、Esc でも動かす
    actions.push({ id: "login", kind: "normal", label: "ログインに戻る", onClick: toLogin });
  }

  return (
    <GuidePage
      title="エラー案内"
      screenId={SCREEN}
      anonymous={!signedIn}
      centered
      headerTools={signedIn ? undefined : <span>販売管理（{side === "portal" ? "医療機関向け" : "社内向け"}）</span>}
      actions={actions}
      keys={signedIn ? undefined : { closeView: toLogin }}
      guide={<GuidePanel title={TITLES[kind]} what={what(kind)} steps={STEPS[kind]} contact={contact} announce />}
    />
  );
}
