// 入れかけの値があるときに、捨てる操作の前に確かめる。戻るときは MSG-C12、ほかの物を出すときは MSG-C25
import { useState, type ReactNode } from "react";
import { message } from "../messages";
import type { Action } from "../parts/ActionBar";
import { ConfirmDialog } from "../parts/Message";
import { discard } from "../screen/SectionTabs";

const KEEP = "いいえ（入力を続ける）";

/** 戻るときに確かめる文とボタン */
export const DISCARD_BACK = { message: message("MSG-C12").text, confirmLabel: "はい（捨てて戻る）", cancelLabel: KEEP };

/** 「一覧へ戻る」「メニューに戻る」の操作。入れかけがあるときだけ捨ててよいかを確かめる。タブのある画面は、入れかけの残るタブの名前を渡す */
export function backAction(label: string, dirty: boolean | readonly string[], onClick: () => void): Action {
  const { targets } = discard({ dirty: typeof dirty === "boolean" ? [] : dirty, operation: "back" });
  const confirm =
    dirty === true || targets.length > 0 ? { ...DISCARD_BACK, target: targets.join("・") || undefined } : undefined;
  return { id: "back", kind: "back", label, onClick, confirm };
}

export function useDiscardConfirm(dirty: boolean): {
  /** 入れかけが無ければすぐ run。あれば確認の窓を出し、捨てると答えたら run */
  guard: (run: () => void) => void;
  dialog: ReactNode;
} {
  const [asked, setAsked] = useState<{ run: () => void } | null>(null);
  return {
    guard: (run) => {
      if (dirty) setAsked({ run });
      else run();
    },
    dialog: asked && (
      <ConfirmDialog
        open
        message={message("MSG-C25").text}
        confirmLabel="はい（捨てる）"
        cancelLabel={KEEP}
        onCancel={() => setAsked(null)}
        onConfirm={() => {
          setAsked(null);
          asked.run();
        }}
      />
    ),
  };
}
