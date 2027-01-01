// SC-34 ヘルプ・問合せ窓口。開いた元の画面は隠して残すので（AppRoot）、戻ると入力の途中へ戻れる
import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate, useSearchParams, type Location } from "react-router";
import type { Action } from "../parts/ActionBar";
import { SelectField } from "../parts/Fields";
import { TableSkeleton } from "../parts/Loading";
import { TextBlock } from "../parts/TextBlock";
import { GuidePage } from "../patterns/forms";
import { isDirty } from "./dirty";
import { DISCARD_BACK } from "./discard";
import { ErrorGuide } from "./ErrorGuide";
import { useFailure } from "./failure";
import { cachedHelp, loadHelp } from "./helpData";
import { screenOf, screenPath } from "./paths";
import { useMe, useSession } from "./session";
import type { Help } from "./types";
import styles from "./HelpScreen.module.css";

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
  // 新しいタブで開いた印（tab）と元の画面の番号は、読んだら URL から履歴の印へ移す（読み直しても残る）。
  // エラー案内からは同じタブで開き、印（back）を持つ
  const [params, setParams] = useSearchParams();
  const { state: passed } = useLocation() as Location<{ back?: boolean; tab?: boolean; screen?: string } | null>;
  const [ownTab] = useState(() => params.has("tab") || passed?.tab === true);
  useEffect(() => {
    if (params.has("tab")) setParams({}, { replace: true, state: { ...passed, tab: true, screen: params.get("tab") } });
  }, [params, setParams, passed]);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    loadHelp().then(setHelp, (error: unknown) => report(error, { load: true }));
  }, [report]);

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  const opened = from ? screenOf(from.pathname, side) : (params.get("tab") ?? passed?.screen);
  const screens = help?.screens ?? [];
  const selected = screens.find((s) => s.screen_id === (chosen ?? opened)) ?? screens[0];
  const restricted = me.password_change_required === true;

  const actions: Action[] = [];
  const goBack = () => {
    if (!ownTab) return void navigate(-1);
    window.close();
    // ブラウザが閉じさせないときは、メニューへ移る
    window.setTimeout(() => navigate("/menu"), 300);
  };
  if (from || ownTab || passed?.back) actions.push({ id: "back", kind: "back", label: "開いた画面へ戻る", onClick: goBack });
  if (!restricted) {
    actions.push({
      id: "menu",
      kind: "back",
      label: "メニューに戻る",
      onClick: () => navigate("/menu"),
      confirm:
        from && isDirty(from.pathname)
          ? DISCARD_BACK
          : undefined,
    });
  }

  return (
    <GuidePage
      title="ヘルプ・問合せ窓口"
      actions={actions}
      fill
      guide={
        !help ? (
          <TableSkeleton columns={2} rows={4} />
        ) : (
          <div className={styles.help}>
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
            <section className={styles.contact} aria-labelledby="help-contact">
              <h2 id="help-contact">問合せの窓口</h2>
              <dl>
                <dt>電話番号</dt>
                <dd>{help.contact.phone_no}</dd>
                <dt>メールアドレス</dt>
                <dd>{help.contact.email}</dd>
                <dt>受付の時間</dt>
                <dd>{help.contact.hours}</dd>
              </dl>
            </section>
          </div>
        )
      }
    />
  );
}
