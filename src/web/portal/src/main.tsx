// 医療機関向けの画面の入口
import { lazy, StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { AppRoot } from "../../shared/app/AppRoot";
import { MenuScreen } from "../../shared/app/MenuScreen";
import "../../shared/styles/base.css";
import { PORTAL_MENU } from "./screens/PortalMenu";

document.documentElement.dataset.side = "portal";

// 部品の見本は開発のサーバだけ。本番のビルドでは条件が偽になり、読み込みごと落ちる
const Catalog = import.meta.env.DEV ? lazy(() => import("../../shared/catalog/Catalog")) : null;

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <AppRoot
      side="portal"
      audience="医療機関向け"
      menu={PORTAL_MENU}
      menuScreen={<MenuScreen menu={PORTAL_MENU} built={[]} />}
      catalog={Catalog}
    />
  </StrictMode>,
);
