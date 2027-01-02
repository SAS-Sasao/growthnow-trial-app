// PA-24 メニューの行・PA-25 よく使う機能・PA-26 パスワードの欄・PA-27 区画のタブの見本。値はすべて架空
import { useId, useState } from "react";
import { PasswordField } from "../../parts/Fields";
import { MenuContext, MenuEntries, type MenuData } from "../../parts/MenuEntries";
import { SectionTabs, TabPanel } from "../../parts/SectionTabs";

const SAMPLE: MenuData = {
  menu: [
    {
      label: "受注",
      items: [
        { screenId: "SC-16", label: "受注検索・一覧" },
        { screenId: "SC-01", label: "受注登録" },
        { screenId: "SC-09", label: "保留受注承認" },
        { screenId: "SC-24", label: "取込エラー注文一覧" },
        { screenId: "SC-25", label: "返品登録" },
      ],
    },
    {
      label: "本人",
      items: [
        { screenId: "SC-32", label: "パスワード変更" },
        { screenId: "SC-34", label: "ヘルプ・問合せ窓口" },
      ],
    },
  ],
  screens: ["SC-16", "SC-01", "SC-09", "SC-24", "SC-25", "SC-32", "SC-34"],
  // SC-25 は登録の一覧に無いので「準備中」になる
  built: ["SC-16", "SC-01", "SC-09", "SC-24"],
  roles: ["SALES_ADMIN"],
};

export function MenuRowsSample() {
  return (
    <MenuContext.Provider value={SAMPLE}>
      <MenuEntries />
    </MenuContext.Provider>
  );
}

/** 役割を 2 つ持つ人。同じ機能は 1 つになり、準備中の SC-25 は出ない */
export function FavoritesSample() {
  return (
    <MenuContext.Provider value={{ ...SAMPLE, roles: ["SALES_ADMIN", "SALES"] }}>
      <MenuEntries />
    </MenuContext.Provider>
  );
}

export function PasswordFieldSample() {
  const [password, setPassword] = useState("");
  return <PasswordField label="パスワード" value={password} onChange={setPassword} autoComplete="current-password" />;
}

const TABS = [
  { name: "基本" },
  { name: "請求先", input: true },
  { name: "納品先", errors: 2 },
  { name: "販売許可", disabled: true },
];

export function SectionTabsSample() {
  const id = useId();
  const [current, setCurrent] = useState("基本");
  return (
    <div>
      <SectionTabs
        id={id}
        label="登録の区画"
        tabs={TABS}
        current={current}
        onSelect={setCurrent}
        note="左右の矢印のキーで移ります"
      />
      {TABS.map(({ name }) => (
        <TabPanel key={name} tabs={id} name={name} current={current}>
          <p>{name}の区画です。</p>
        </TabPanel>
      ))}
    </div>
  );
}
