// 入れかけの値があるときに、捨てる操作の前に確かめる（メニューに戻るときと同じ共通メッセージ）
import { useState, type ReactNode } from "react";
import { message } from "../messages";
import { ConfirmDialog } from "../parts/Message";

export interface DiscardLabels {
  confirmLabel: string;
  cancelLabel: string;
}

export function useDiscardConfirm(dirty: boolean): {
  /** 入れかけが無ければすぐ run。あれば確認の窓を出し、捨てると答えたら run */
  guard: (labels: DiscardLabels, run: () => void) => void;
  dialog: ReactNode;
} {
  const [asked, setAsked] = useState<(DiscardLabels & { run: () => void }) | null>(null);
  return {
    guard: (labels, run) => {
      if (dirty) setAsked({ ...labels, run });
      else run();
    },
    dialog: asked && (
      <ConfirmDialog
        open
        message={message("MSG-C12").text}
        confirmLabel={asked.confirmLabel}
        cancelLabel={asked.cancelLabel}
        onCancel={() => setAsked(null)}
        onConfirm={() => {
          setAsked(null);
          asked.run();
        }}
      />
    ),
  };
}
