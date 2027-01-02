// 欄を「一度入って出た」と覚える範囲。画面が欄の中身を入れ替えたら（登録が済んで空に戻した・新しく入れるにした）、触っていない扱いに戻す
import {
  createContext,
  useContext,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type FocusEvent,
  type ReactNode,
  type RefObject,
} from "react";

interface Round {
  count: number;
  /** 入れ替えたときに選んでいた欄。続けて画面が最初の欄へ移るのを、利用者が離れたのと分ける */
  held: RefObject<Element | null> | null;
}

const Current = createContext<Round>({ count: 0, held: null });

/** 登録の欄を囲む。value は、画面が欄の中身を入れ替えた回数 */
export function FieldRound({ value, children }: { value: number; children: ReactNode }) {
  const held = useRef<Element | null>(null);
  useLayoutEffect(() => {
    held.current = document.activeElement;
  }, [value]);
  useEffect(() => {
    const timer = setTimeout(() => (held.current = null));
    return () => clearTimeout(timer);
  }, [value]);
  return <Current.Provider value={{ count: value, held }}>{children}</Current.Provider>;
}

/** 欄を離れたか。resetKey は、欄の 1 つだけを触っていない扱いに戻すとき */
export function useLeft(resetKey = 0): { left: boolean; leave: (event: FocusEvent) => void } {
  const { count, held } = useContext(Current);
  const now = `${count}:${resetKey}`;
  const [leftAt, setLeftAt] = useState<string | null>(null);
  return {
    left: leftAt === now,
    leave: (event) => {
      // 窓が開いて欄から外れたのも、利用者が離れたのではない（送った後に画面が空にした欄へ、必須の誤りを出さない）
      if (event.relatedTarget?.closest("dialog") || held?.current === event.target) return;
      setLeftAt(now);
    },
  };
}
