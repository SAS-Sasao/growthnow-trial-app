// 画面を移っても出る知らせ（完了は短い時間で消える）。右上の 1 か所に出す
import { createContext, useContext, type ReactNode } from "react";
import { ToastRegion, useToasts } from "../parts/Message";

type Notify = ReturnType<typeof useToasts>["show"];

const NotifyContext = createContext<Notify>(() => {});

export function NotifyProvider({ children }: { children: ReactNode }) {
  const { toasts, show, dismiss } = useToasts();
  return (
    <NotifyContext.Provider value={show}>
      {children}
      <ToastRegion toasts={toasts} onDismiss={dismiss} />
    </NotifyContext.Provider>
  );
}

export const useNotify = (): Notify => useContext(NotifyContext);
