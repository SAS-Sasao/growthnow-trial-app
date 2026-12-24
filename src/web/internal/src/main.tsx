// 社内向けの画面の入口
import { lazy, StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { AppRoot } from "../../shared/app/AppRoot";
import "../../shared/styles/base.css";
import { INTERNAL_MENU, InternalMenu } from "./screens/InternalMenu";
import { OperationLogsScreen } from "./screens/OperationLogs";
import { UsersScreen } from "./screens/Users";

document.documentElement.dataset.side = "internal";

// 部品の見本は開発のサーバだけ。本番のビルドでは条件が偽になり、読み込みごと落ちる
const Catalog = import.meta.env.DEV ? lazy(() => import("../../shared/catalog/Catalog")) : null;

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <AppRoot
      side="internal"
      audience="社内向け"
      menu={INTERNAL_MENU}
      menuScreen={<InternalMenu />}
      screens={[
        { screenId: "SC-22", element: <UsersScreen /> },
        { screenId: "SC-23", element: <OperationLogsScreen /> },
      ]}
      catalog={Catalog}
    />
  </StrictMode>,
);
