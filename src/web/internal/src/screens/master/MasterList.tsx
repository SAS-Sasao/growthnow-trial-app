// SC-21 マスタ一覧。タブでマスタの種類を切り替える。タブと「新しく登録」は役割で出し分ける
import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { TabbedListPage, useRetainedState, type Action } from "../../../../shared";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import { useFailure } from "../../../../shared/app/failure";
import { screenPath } from "../../../../shared/app/paths";
import { useMe } from "../../../../shared/app/session";
import { can_start } from "../../../../shared/screen/KeyBar";
import { openable } from "../../../../shared/screen/ListPage";
import type { TabProps, TabView } from "./listCommon";
import { useBillingTab } from "./listBillingParties";
import { useContractPriceTab } from "./listContractPrices";
import { useInstitutionTab } from "./listInstitutions";
import { useProductTab } from "./listProducts";
import { useCodes } from "./masterCodes";
import {
  ACCOUNTING,
  BRANCH_MANAGER,
  IT_ADMIN,
  LOGISTICS,
  PRODUCT,
  QA,
  SALES,
  SALES_ADMIN,
  hasRole,
} from "./masterRoles";

/** roles は検索の API を呼べる役割。「新しく登録」と行を開ける役割は screen/ の KeyBar.ts と ListPage.ts が持つ */
const TABS = [
  {
    value: "institutions",
    label: "医療機関",
    screenId: "SC-06",
    roles: [SALES, SALES_ADMIN, ACCOUNTING, QA, IT_ADMIN, BRANCH_MANAGER],
  },
  { value: "billing", label: "請求先", screenId: "SC-29", roles: [ACCOUNTING, SALES_ADMIN] },
  {
    value: "products",
    label: "商品",
    screenId: "SC-07",
    roles: [SALES, SALES_ADMIN, LOGISTICS, QA, PRODUCT, BRANCH_MANAGER],
  },
  { value: "contract-prices", label: "契約単価", screenId: "SC-08", roles: [SALES, SALES_ADMIN, BRANCH_MANAGER] },
] as const;

type TabKey = (typeof TABS)[number]["value"];

export function MasterListScreen() {
  const me = useMe();
  const navigate = useNavigate();
  const failure = useFailure();
  const [params] = useSearchParams();
  const offices = useCodes("sales-offices");
  const employees = useCodes("employees");
  const classes = useCodes("device-classes");

  const tabs = TABS.filter((tab) => hasRole(me.roles, ...tab.roles));
  const [chosen, setChosen] = useRetainedState<TabKey>("master-tab", tabs[0]?.value ?? "institutions");
  // メニューの販売許可の件数から来たときは医療機関のタブで、その条件の入った「ほかの条件」を開いておく
  const [fromMenu] = useState(params.get("license") === "expiring");
  const wanted = params.get("license") ? "institutions" : chosen;
  const current = tabs.find((tab) => tab.value === wanted) ?? tabs[0];
  // 下の医療機関のタブが URL の印を外した後も、医療機関のタブのままにする（先に書いた effect が先に動く）
  useEffect(() => {
    if (params.get("license")) setChosen("institutions");
  }, [params]);

  const props = (value: TabKey): TabProps => {
    const tab = TABS.find((t) => t.value === value)!;
    return {
      roles: me.roles,
      canOpen: openable({ tab: tab.label, roles: me.roles }).open,
      onError: (error, on) => failure.report(error, { on }),
      onSearch: failure.clear,
    };
  };
  const views: Record<TabKey, TabView> = {
    institutions: useInstitutionTab({
      ...props("institutions"),
      active: current?.value === "institutions",
      fromMenu,
      offices,
      employees,
    }),
    billing: useBillingTab(props("billing")),
    products: useProductTab({ ...props("products"), classes }),
    "contract-prices": useContractPriceTab({ ...props("contract-prices"), offices, employees }),
  };

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;
  if (!current) return <ErrorGuide kind="forbidden" />;

  const actions: Action[] = [
    { id: "menu", kind: "back", label: "メニューに戻る", onClick: () => navigate(screenPath("SC-14")) },
  ];
  if (can_start({ screen: "SC-21", tab: current.label, roles: me.roles })) {
    actions.push({
      id: "new",
      kind: "normal",
      label: "新しく登録",
      short: "新規",
      fkey: "F2",
      onClick: () => navigate(screenPath(current.screenId)),
    });
  }

  return (
    <TabbedListPage
      title="マスタ一覧"
      tabs={{
        items: tabs.map(({ value, label }) => ({ value, label })),
        value: current.value,
        onChange: (value) => {
          failure.clear();
          setChosen(value as TabKey);
        },
      }}
      alerts={failure.notice(() => {})}
      search={views[current.value].search}
      list={views[current.value].list}
      actions={actions}
      keys={views[current.value].keys}
      tip={openable({ tab: current.label, roles: me.roles }).tip ?? ""}
    />
  );
}
