// SC-34 ヘルプ・問合せ窓口。開いた元の画面は隠して残すので（AppRoot）、戻ると入力の途中へ戻れる
import { useEffect, useRef, useState } from "react";
import { useNavigate, type Location } from "react-router";
import { message } from "../messages";
import type { Action } from "../parts/ActionBar";
import { FieldList } from "../parts/FieldList";
import { SelectField } from "../parts/Fields";
import { TableSkeleton } from "../parts/Loading";
import { TextBlock } from "../parts/TextBlock";
import { GuidePage } from "../patterns/forms";
import { isDirty } from "./dirty";
import { ErrorGuide } from "./ErrorGuide";
import { useFailure } from "./failure";
import { cachedHelp, loadHelp } from "./helpData";
import { screenOf, screenPath } from "./paths";
import { useMe, useSession } from "./session";
import type { Help } from "./types";

// 入口が無い画面（ログインの前とエラーの案内、この画面）は開くリンクを出さない
const NOT_OPENABLE = ["SC-11", "SC-31", "SC-33", "SC-34"];

export function HelpScreen({ from }: { from?: Location }) {
  const { side } = useSession();
  const me = useMe();
  const navigate = useNavigate();
  const failure = useFailure();
  const [help, setHelp] = useState<Help | null>(cachedHelp);
  const [chosen, setChosen] = useState<string | null>(null);
  const started = useRef(false);
  const report = failure.report;

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    loadHelp().then(setHelp, (error: unknown) => report(error, { load: true }));
  }, [report]);

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  const opened = from ? screenOf(from.pathname, side) : undefined;
  const screens = help?.screens ?? [];
  const selected = screens.find((s) => s.screen_id === (chosen ?? opened)) ?? screens[0];
  const restricted = me.password_change_required === true;

  const actions: Action[] = [];
  if (from) actions.push({ id: "back", kind: "back", label: "開いた画面へ戻る", onClick: () => navigate(-1) });
  if (!restricted) {
    actions.push({
      id: "menu",
      kind: "back",
      label: "メニューに戻る",
      onClick: () => navigate("/menu"),
      confirm:
        from && isDirty(from.pathname)
          ? { message: message("MSG-C12").text, confirmLabel: "捨てて戻る", cancelLabel: "戻らない" }
          : undefined,
    });
  }

  return (
    <GuidePage
      title="ヘルプ・問合せ窓口"
      actions={actions}
      guide={
        !help ? (
          <TableSkeleton columns={2} rows={4} />
        ) : (
          <>
            {selected && (
              <TextBlock
                title={`${selected.screen_name}の使い方`}
                text={selected.usage}
                link={
                  NOT_OPENABLE.includes(selected.screen_id) || restricted
                    ? undefined
                    : { to: screenPath(selected.screen_id), label: `${selected.screen_name}の画面を開く` }
                }
              >
                <SelectField
                  label="画面の一覧"
                  value={selected.screen_id}
                  onChange={setChosen}
                  options={screens.map((s) => ({ value: s.screen_id, label: s.screen_name }))}
                />
              </TextBlock>
            )}
            <FieldList
              items={[
                { label: "電話番号", value: help.contact.phone_no, kind: "code" },
                { label: "メールアドレス", value: help.contact.email },
                { label: "受付の時間", value: help.contact.hours },
              ]}
            />
          </>
        )
      }
    />
  );
}
