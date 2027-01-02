// PA-23 メッセージの窓を、画面より上の 1 か所で 1 つずつ出す。画面を移っても続き、閉じるまで消えない
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useLocation } from "react-router";
import { MessageWindow, useAsking, type WindowNote } from "../parts/Message";
import { arrive, returnTo } from "../parts/returning";
import { next, push } from "../screen/MessageQueue";
import { of as returnOf } from "../screen/ReturnTarget";
import { screenOf } from "./paths";

export type Notify = (note: WindowNote) => void;

/** ログインの期限切れ。出ている窓とほかの知らせを捨てて、先に出す */
const EXPIRED = "MSG-C06";

const NotifyContext = createContext<Notify>(() => {});

interface Shown {
  /** 出している窓。番号は窓ごとに変わり、続けて出しても開き直す */
  now: { no: number; note: WindowNote } | null;
  waiting: readonly WindowNote[];
}

function take({ now }: Shown, all: readonly WindowNote[]): Shown {
  const { message, rest } = next(all);
  return { now: message && { no: (now?.no ?? 0) + 1, note: message }, waiting: rest };
}

/** 同じ回に届いた物は、並べ終わってから先の物を出す（出すのは NotifyProvider の中） */
function add(shown: Shown, note: WindowNote): Shown {
  const { now, waiting } = shown;
  if (note.id === EXPIRED) return take(shown, push(waiting, note));
  return { now, waiting: now ? push([now.note, ...waiting], note).slice(1) : push(waiting, note) };
}

/** moved は、窓を出した後に画面を移ったとき */
function hintOf({ items, returnTo: name, onClose }: WindowNote, moved: boolean): string {
  if (moved || (!name && onClose)) return "Enter か Esc で閉じます。";
  if (!name) return "Enter か Esc で閉じ、元の所へ戻ります。";
  return `Enter か Esc で閉じ、${items?.length ? `最初の誤りの欄（${name}）` : name}へ戻ります。`;
}

export function NotifyProvider({ children }: { children: ReactNode }) {
  const [shown, setShown] = useState<Shown>({ now: null, waiting: [] });
  const asking = useAsking();
  const { pathname, key } = useLocation();
  /** 閉じた窓の戻り先。続けて窓が出る間は待ち、先に閉じた方の戻り先を使う */
  const closed = useRef<{ name?: string; from: string; key: string; moves: boolean; returned?: boolean } | null>(null);
  /** 知らせを出した画面の道筋。窓が出る前に画面を移ることがある */
  const places = useRef(new WeakMap<WindowNote, string>());
  const here = useRef(pathname);
  useLayoutEffect(() => {
    here.current = pathname;
  }, [pathname]);
  const notify = useCallback<Notify>((note) => {
    places.current.set(note, here.current);
    setShown((now) => add(now, note));
  }, []);
  const note = shown.now?.note;
  const from = (note && places.current.get(note)) ?? pathname;
  const quiet = !note && shown.waiting.length === 0;

  useLayoutEffect(() => {
    if (!note && !quiet) setShown((now) => (now.now ? now : take(now, now.waiting)));
  }, [note, quiet]);

  useEffect(() => {
    const back = closed.current;
    if (!quiet || !back) return;
    if (back.from === pathname) {
      if (!back.returned) returnTo(back.name);
      back.returned = true;
      // 閉じた後に画面を移る知らせは、移り終わるのを待つ。同じ道筋で開き直したとき（新規 → 登録した 1 件）も、移り終わりに数える
      if (!back.moves || back.key !== key) closed.current = null;
      return;
    }
    closed.current = null;
    const movedTo = screenOf(pathname, "internal");
    arrive(movedTo ? returnOf({ kind: "完了", screen: movedTo, movedTo }).to : null);
  }, [quiet, pathname, key]);

  return (
    <NotifyContext.Provider value={notify}>
      {children}
      {shown.now && note && !asking && (
        <MessageWindow
          key={shown.now.no}
          kind={note.kind}
          text={note.text}
          target={note.target}
          items={note.items}
          hint={hintOf(note, from !== pathname)}
          onAnswer={() => {
            if (!closed.current?.name) {
              closed.current = { name: note.returnTo, from, key, moves: note.onClose !== undefined && !note.returnTo };
            }
            setShown((now) => (now.now?.note === note ? take(now, now.waiting) : now));
            note.onClose?.();
          }}
        />
      )}
    </NotifyContext.Provider>
  );
}

export const useNotify = (): Notify => useContext(NotifyContext);
