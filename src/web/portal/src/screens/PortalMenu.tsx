// SC-15 メニュー（医療機関向け）の入口の並び。出すかは /me の使える画面で決まる
export const PORTAL_MENU = [
  {
    label: "注文",
    items: [
      { screenId: "SC-02", label: "Web 注文" },
      { screenId: "SC-18", label: "注文履歴" },
    ],
  },
  { label: "預託在庫", items: [{ screenId: "SC-04", label: "消費報告" }] },
  { label: "請求書", items: [{ screenId: "SC-13", label: "請求書ダウンロード" }] },
  {
    label: "本人",
    items: [
      { screenId: "SC-32", label: "パスワード変更" },
      { screenId: "SC-34", label: "ヘルプ・問合せ窓口" },
    ],
  },
] as const;
