// 社内向けの画面の入口
import { lazy, StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { AppRoot } from "../../shared/app/AppRoot";
import "../../shared/styles/base.css";
import { INTERNAL_MENU, InternalMenu } from "./screens/InternalMenu";
import { BillingPartyScreen } from "./screens/master/BillingParty";
import { BusinessCalendarScreen } from "./screens/master/BusinessCalendar";
import { InstitutionScreen } from "./screens/master/Institution";
import { MasterListScreen } from "./screens/master/MasterList";
import { ContractPriceScreen } from "./screens/master/ContractPrice";
import { InvoiceIssuerScreen } from "./screens/master/InvoiceIssuer";
import { ProductScreen } from "./screens/master/Product";
import { OperationLogsScreen } from "./screens/OperationLogs";
import { UsersScreen } from "./screens/Users";

document.documentElement.dataset.side = "internal";

// 部品の見本は開発のサーバだけ。本番のビルドでは条件が偽になり、読み込みごと落ちる
const Catalog = import.meta.env.DEV ? lazy(() => import("../../shared/catalog/Catalog")) : null;

// 作ってある画面の登録の一覧。メニューはここに無い画面を「準備中」にする
const SCREENS = [
  { screenId: "SC-06", element: <InstitutionScreen /> },
  { screenId: "SC-21", element: <MasterListScreen /> },
  { screenId: "SC-29", element: <BillingPartyScreen /> },
  { screenId: "SC-07", element: <ProductScreen /> },
  { screenId: "SC-08", element: <ContractPriceScreen /> },
  { screenId: "SC-35", element: <BusinessCalendarScreen /> },
  { screenId: "SC-36", element: <InvoiceIssuerScreen /> },
  { screenId: "SC-22", element: <UsersScreen /> },
  { screenId: "SC-23", element: <OperationLogsScreen /> },
];

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <AppRoot
      side="internal"
      audience="社内向け"
      menu={INTERNAL_MENU}
      menuScreen={<InternalMenu built={SCREENS.map((screen) => screen.screenId)} />}
      screens={SCREENS}
      catalog={Catalog}
    />
  </StrictMode>,
);
