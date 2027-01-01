// 画面を移っても出る知らせ（完了は短い時間で消える）。右上の 1 か所に出す
import { createContext, useCallback, useContext, type ReactNode } from "react";
import { ToastRegion, useToasts, type WindowNote } from "../parts/Message";

export type Notify = (note: WindowNote) => void;

const NotifyContext = createContext<Notify>(() => {});

export function NotifyProvider({ children }: { children: ReactNode }) {
  const { toasts, show, dismiss } = useToasts();
  // 窓に替わるまでは、閉じるのを待たずに続きへ進む
  const notify = useCallback<Notify>(
    (note) => {
      show(note);
      note.onClose?.();
    },
    [show],
  );
  return (
    <NotifyContext.Provider value={notify}>
      {children}
      <ToastRegion toasts={toasts} onDismiss={dismiss} />
    </NotifyContext.Provider>
  );
}

export const useNotify = (): Notify => useContext(NotifyContext);
