// SC-33 エラー案内。何が起きたか・次にすること・問合せの窓口。文言は画面が持つので、API が止まっていても出る
import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { message } from "../messages";
import { GuidePanel, type GuideAction } from "../parts/GuidePanel";
import { GuidePage } from "../patterns/forms";
import type { GuideKind } from "./failure";
import { cachedHelp, loadHelp } from "./helpData";
import { useSession } from "./session";
import type { Help } from "./types";

const TITLES: Readonly<Record<GuideKind, string>> = {
  forbidden: "権限がありません",
  notfound: "見つかりません",
  stopped: "システムを利用できません",
};

const STEPS: Readonly<Record<GuideKind, readonly string[]>> = {
  forbidden: ["メニューに戻り、使える画面から操作してください。", "この画面が必要なときは、問合せの窓口へご連絡ください。"],
  notfound: ["メニューに戻り、探し直してください。"],
  stopped: ["時間をおいて、もう一度操作してください。", "続くときは問合せの窓口へご連絡ください。"],
};

function what(kind: GuideKind): string {
  if (kind === "forbidden") return message("MSG-C05").text;
  if (kind === "stopped") return message("MSG-C17").text;
  return "お探しの画面やデータは見つかりません。メニューに戻ってやり直してください";
}

export function ErrorGuide({ kind }: { kind: GuideKind }) {
  const navigate = useNavigate();
  const { state, refresh } = useSession();
  const failed = state.status === "failed";
  const signedIn = state.status === "authed" || (state.status === "failed" && state.signedIn);
  const [help, setHelp] = useState<Help | null>(cachedHelp);

  useEffect(() => {
    // 窓口は前に読んだ値が無ければ読む。読めないときは入口の案内だけにする
    if (!signedIn || cachedHelp()) return;
    loadHelp().then(setHelp, () => {});
  }, [signedIn]);

  const actions: readonly [GuideAction] = signedIn
    ? [{ label: "ヘルプ・問合せ窓口", to: "/help" }]
    : [{ label: "ログインに戻る", to: "/login" }];
  const contact = help
    ? `問合せの窓口: 電話 ${help.contact.phone_no} ／ ${help.contact.email}（受付 ${help.contact.hours}）`
    : "問合せの窓口は、ヘルプ・問合せ窓口でご確認ください。";

  const toMenu = async () => {
    // ログインの確認で止まっていたときは、読み直せてから進む
    if (!failed || (await refresh())) navigate("/menu");
  };

  return (
    <GuidePage
      title="エラー案内"
      actions={signedIn ? [{ id: "menu", kind: "back", label: "メニューに戻る", onClick: () => void toMenu() }] : undefined}
      guide={<GuidePanel title={TITLES[kind]} what={what(kind)} steps={STEPS[kind]} actions={actions} contact={contact} announce />}
    />
  );
}
