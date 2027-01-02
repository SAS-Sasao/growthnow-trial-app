// PA-01 操作の帯。社内向けはキーの帯、医療機関向けと携帯の幅・ログインの前はボタンの帯。
// 戻るの 1 つ目は、上の帯（PA-14）の左に出す。キーの割り当ては screen/KeyBar.ts
import { useContext, useEffect, useId, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { useLocation } from "react-router";
import { items, resolve, type KeyOp, type KeyPress, type ResolvedOp, type ScreenState } from "../screen/KeyBar";
import { BackSlot, HelpAddress } from "./AppShell";
import { ConfirmDialog } from "./Message";
import { openTab, type SectionTabsProps } from "./SectionTabs";
import { NARROW, useShell } from "./ShellProvider";
import styles from "./ActionBar.module.css";

export interface ActionConfirm {
  message: string;
  /** 対象の番号と名前。文の下に出す */
  target?: string;
  confirmLabel: string;
  cancelLabel: string;
}

/** 検索条件の区画の操作（キーの帯の F3 と F4）と、Esc で先に閉じる物 */
export interface SearchKeys {
  search?: () => void;
  clear?: () => void;
  /** 「探す」が画面の主な操作。F9 は使わず、Ctrl+Enter で探す */
  primary?: boolean;
  /** 見るだけの欄が開いているときだけ渡す。Esc は戻るより先にこれを動かす */
  closeView?: () => void;
}

interface ActionBase {
  id: string;
  /** 起きることを書く（受注を登録） */
  label: string;
  /** キーの帯に出す短い言い方（登録）。読み上げの名前は label のまま */
  short?: string;
  /** 新しく入れる操作に付ける。主な操作（F9）と戻る（Esc）は kind で決まる */
  fkey?: "F2";
  onClick: () => void;
  /** 値があるときは押せない。理由の文を帯に出す */
  disabledReason?: string;
  /** 処理の途中は二度押せないようにする */
  busy?: boolean;
  /** false の操作は出さない。見え方だけで、権限は API が確かめる */
  allowed?: boolean;
}

/** 取り返せない操作は確認の文を必ず持つ */
export type Action = ActionBase &
  ({ kind: "primary" | "normal" | "back"; confirm?: ActionConfirm } | { kind: "danger"; confirm: ActionConfirm });

const ORDER: Readonly<Record<Action["kind"], number>> = { primary: 0, normal: 1, danger: 2, back: 3 };
const byKind = (a: Action, b: Action) => ORDER[a.kind] - ORDER[b.kind];

/** 帯に出す文字と、読み上げの名前（検索条件の区画のボタンと分かれるように、中身を足す） */
const KEY_TEXT: Readonly<Record<KeyOp, { text: string; name?: string }>> = {
  back: { text: "戻る" },
  help: { text: "ヘルプ" },
  new: { text: "新規" },
  search: { text: "探す", name: "今の条件で探す" },
  clear: { text: "条件を消す", name: "検索の条件を消す" },
  prevTab: { text: "前のタブ" },
  nextTab: { text: "次のタブ" },
  primary: { text: "登録" },
};

const SEARCH = "探す";
const isFunctionKey = (key: string) => /^F\d+$/.test(key);

/** 操作を押したときの動き。確認の文があれば窓を通す */
function usePress(actions: readonly Action[]): { press: (action: Action) => void; dialog: ReactNode } {
  const [asking, setAsking] = useState<string | null>(null);
  const pending = actions.find((a) => a.id === asking);
  return {
    press: (action) => {
      if (action.disabledReason || actions.some((a) => a.busy)) return;
      if (action.confirm) setAsking(action.id);
      else action.onClick();
    },
    dialog: pending?.confirm && (
      <ConfirmDialog
        open
        {...pending.confirm}
        danger={pending.kind === "danger"}
        onCancel={() => setAsking(null)}
        onConfirm={() => {
          setAsking(null);
          pending.onClick();
        }}
      />
    ),
  };
}

function ActionItem({
  action,
  onPress,
  reasonId,
}: {
  action: Action;
  onPress: (action: Action) => void;
  reasonId?: string;
}) {
  return (
    <button
      type="button"
      data-variant={action.kind === "primary" || action.kind === "danger" ? action.kind : undefined}
      aria-disabled={action.disabledReason || action.busy ? true : undefined}
      aria-describedby={reasonId}
      aria-keyshortcuts={action.kind === "primary" ? "Control+Enter" : undefined}
      onClick={() => onPress(action)}
    >
      {action.label}
    </button>
  );
}

/** 1 つの区画だけに使う操作のボタンの並び。その区画の中に置く。キーは当てない */
export function PaneActions({ actions }: { actions: readonly Action[] }) {
  const id = useId();
  const shown = actions.filter((a) => a.allowed !== false);
  const { press, dialog } = usePress(shown);
  if (shown.length === 0) return null;
  return (
    <div className={styles.pane}>
      {shown.map((a) => (
        <ActionItem key={a.id} action={a} onPress={press} reasonId={a.disabledReason ? `${id}-${a.id}` : undefined} />
      ))}
      {shown.map(
        (a) =>
          a.disabledReason && (
            <span key={a.id} id={`${id}-${a.id}`} className={styles.reason}>
              {a.disabledReason}
            </span>
          ),
      )}
      {dialog}
    </div>
  );
}

const watchNarrow = (changed: () => void) => {
  const query = window.matchMedia(NARROW);
  query.addEventListener("change", changed);
  return () => query.removeEventListener("change", changed);
};

export interface ActionBarProps {
  actions: readonly Action[];
  /** 帯の右の端に置く部品（CSV と PDF の出力）。あるときは、右の端の案内の文を出さない */
  tools?: ReactNode;
  keys?: SearchKeys;
  /** 画面の区画のタブ（F7 前のタブ・F8 次のタブ）。タブの無い画面は渡さない */
  tabs?: SectionTabsProps;
  /** 帯の右の端に出す短い案内。省くと、主な操作があるときに Ctrl+Enter の案内を出す。tools があるときは出さない */
  tip?: string;
  /** 処理の途中を知らせる所に出す短い知らせ。処理の途中は「処理しています」を先に出す */
  notice?: string;
  /** ログインの前の画面 */
  anonymous?: boolean;
}

export function ActionBar({ actions, tools, keys = {}, tabs, tip, notice, anonymous }: ActionBarProps) {
  const id = useId();
  const slot = useContext(BackSlot);
  const helpAddress = useContext(HelpAddress);
  const { helpTo, helpHidden } = useShell();
  const { pathname } = useLocation();
  useSyncExternalStore(watchNarrow, () => window.matchMedia(NARROW).matches);

  const shown = actions.filter((a) => a.allowed !== false).sort(byKind);
  const { press, dialog } = usePress(shown);
  const [back, ...otherBacks] = shown.filter((a) => a.kind === "back");
  const primary = shown.find((a) => a.kind === "primary");
  const fresh = shown.find((a) => a.fkey === "F2");
  const busy = shown.some((a) => a.busy);
  // 押せない理由が同じ操作は、文を 1 つにまとめて同じ文を指す
  const reasons = [...new Set(shown.flatMap((a) => a.disabledReason ?? []))];
  const reasonId = (a?: Action) =>
    a?.disabledReason ? `${id}-reason-${reasons.indexOf(a.disabledReason)}` : undefined;

  const state = (): ScreenState => ({
    side: document.documentElement.dataset.side === "portal" ? "portal" : "internal",
    width: window.innerWidth,
    signedIn: !anonymous && !helpHidden,
    ops: {
      back: back?.label,
      help: helpHidden || pathname === helpTo ? undefined : "ヘルプ",
      new: fresh?.label,
      search: keys.search && SEARCH,
      clear: keys.clear && "条件を消す",
    },
    primary: primary?.label ?? (keys.primary ? SEARCH : null),
    tab: tabs?.current,
    tabs: tabs?.tabs.map((t) => t.name),
    closed: tabs?.tabs.filter((t) => t.disabled).map((t) => t.name),
    open: document.querySelector("dialog[open]") ? ["window"] : keys.closeView ? ["view"] : [],
    busy,
  });

  const run: Partial<Record<ResolvedOp, () => void>> = {
    back: back && (() => press(back)),
    help: () => window.open(helpAddress, "_blank", "noopener"),
    new: fresh && (() => press(fresh)),
    search: keys.search,
    clear: keys.clear,
    primary: primary && (() => press(primary)),
    closeView: keys.closeView,
  };
  const act = (key: KeyPress) => {
    const { op, to, prevent } = resolve(key, state());
    if (tabs && to !== undefined) openTab(tabs, to);
    else if (op) run[op]?.();
    return prevent;
  };

  const latest = useRef<(e: KeyboardEvent) => void>(() => {});
  latest.current = (e) => {
    const prevent = act({
      key: e.key,
      ctrl: e.ctrlKey,
      modified: e.altKey || e.metaKey || e.shiftKey,
      repeat: e.repeat,
      composing: e.isComposing || e.keyCode === 229,
    });
    if (prevent) e.preventDefault();
  };
  useEffect(() => {
    // 小窓はキーを外へ伝えないので、ファンクションキーは先に受けてブラウザの動きを止める。
    // Esc と Ctrl+Enter は、候補を閉じるなど部品が先に使った残りだけを受ける
    const first = (e: KeyboardEvent) => {
      if (isFunctionKey(e.key)) latest.current(e);
    };
    const last = (e: KeyboardEvent) => {
      if (!isFunctionKey(e.key) && !e.defaultPrevented) latest.current(e);
    };
    document.addEventListener("keydown", first, true);
    document.addEventListener("keydown", last);
    return () => {
      document.removeEventListener("keydown", first, true);
      document.removeEventListener("keydown", last);
    };
  }, []);

  const now = state();
  const keyItems = now.signedIn ? items(now).keys : [];
  const withKeys = keyItems.length > 0;
  const middle = shown.filter((a) => a.kind === "normal" && !(withKeys && a === fresh));
  const danger = shown.filter((a) => a.kind === "danger");
  const button = (a: Action) => (
    <ActionItem key={a.id} action={busy ? { ...a, busy } : a} onPress={press} reasonId={reasonId(a)} />
  );

  const keyButton = ({ key, op, label, enabled }: (typeof keyItems)[number]) => {
    const action = op === "primary" ? primary : op === "new" ? fresh : undefined;
    const { text, name = text } = KEY_TEXT[op];
    const off = !enabled || Boolean(action?.disabledReason || action?.busy);
    const code = op === "back" ? "Escape" : key;
    return (
      <button
        key={key}
        type="button"
        className={styles.key}
        data-variant={op === "primary" && !off ? "primary" : undefined}
        aria-label={action ? label : name}
        aria-disabled={off ? true : undefined}
        aria-describedby={reasonId(action)}
        aria-keyshortcuts={op === "primary" ? `${code} Control+Enter` : code}
        onClick={() => void act({ key: code })}
      >
        <kbd>{key}</kbd>
        {op === "primary" && action ? (action.short ?? action.label) : text}
      </button>
    );
  };

  const working = (
    <span className={styles.busy} role="status">
      {busy ? "処理しています" : notice}
    </span>
  );
  const hint = tip ?? (primary && `Ctrl+Enter でも${primary.short ?? primary.label}`);
  const hasBar = withKeys || tools || primary || middle.length + danger.length + otherBacks.length > 0;

  return (
    <>
      {slot &&
        back &&
        createPortal(
          <button
            type="button"
            className={styles.back}
            aria-disabled={back.disabledReason || busy ? true : undefined}
            // ログインの前の画面は、キーの割り当てを知らせない（キーの帯を出さない。SC-31）
            aria-keyshortcuts={anonymous ? undefined : "Escape"}
            onClick={() => {
              if (!busy) press(back);
            }}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M15 5l-7 7 7 7" />
            </svg>
            {back.label}
          </button>,
          slot,
        )}
      {hasBar && (
        <div className={styles.bar} role="group" aria-label="操作" data-keys={withKeys || undefined}>
          {withKeys && keyItems.filter((k) => k.op !== "primary").map(keyButton)}
          {working}
          {!withKeys && primary && button(primary)}
          {middle.map(button)}
          {danger.map(button)}
          {otherBacks.map(button)}
          {withKeys && keyItems.filter((k) => k.op === "primary").map(keyButton)}
          {reasons.map((reason, index) => (
            <span key={reason} className={styles.reason} id={`${id}-reason-${index}`}>
              {reason}
            </span>
          ))}
          {tools ? (
            <div className={styles.tools}>{tools}</div>
          ) : (
            withKeys && reasons.length === 0 && hint && <span className={styles.tip}>{hint}</span>
          )}
        </div>
      )}
      {dialog}
    </>
  );
}
