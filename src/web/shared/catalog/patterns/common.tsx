// 型の見本で共通に使う架空の値とメニュー（社内のメニューの区切りは SC-14。どの見本も同じ並び）
import type { MenuGroup, ShellSettings, ShellUser } from "../../parts/ShellProvider";
import { StatusMark } from "../../parts/StatusMark";
import { statusValue } from "../../statuses";

// 見本の無い画面は目次へ。end を付けるので、見本の頁で「今の画面」にならない
const item = (label: string, path = "") => ({ label, to: path ? `/catalog/${path}` : "/catalog", end: true });

export const MENU: MenuGroup[] = [
  {
    label: "受注",
    items: [
      item("受注検索・一覧", "pt-01"),
      item("受注登録", "pt-06"),
      item("保留受注承認", "pt-12"),
      item("取込エラー注文一覧", "pt-11"),
      item("返品登録"),
    ],
  },
  {
    label: "在庫と回収",
    items: [
      item("在庫照会"),
      item("預託在庫消費一覧"),
      item("消費報告確認"),
      item("棚卸差登録"),
      item("引き上げ登録"),
      item("回収対象検索"),
    ],
  },
  { label: "請求", items: [item("請求書検索・一覧"), item("入金消込", "pt-02"), item("請求書発行元設定")] },
  { label: "帳票とマスタ", items: [item("帳票出力", "pt-05"), item("マスタ一覧", "pt-04")] },
  {
    label: "管理",
    items: [
      item("利用者・権限管理"),
      item("操作記録照会"),
      item("送信エラー一覧", "pt-03"),
      item("営業日カレンダー登録"),
    ],
  },
  { label: "本人", items: [item("パスワード変更", "pt-13"), item("ヘルプ・問合せ窓口", "pt-14")] },
];

/** ログインの前の見本の設定 */
export const ANONYMOUS: ShellSettings = {
  user: null,
  passwordChangeTo: "/catalog/pt-13",
  loginTo: "/catalog/pt-10",
};

const signedIn = (name: string, role: string): ShellSettings => {
  // 見本の利用者の切り替えは表示の違いだけなので、識別は同じにする（ログインの前との間だけ交代になる）
  const user: ShellUser = { id: "sample", name, role, mustChangePassword: false };
  return { ...ANONYMOUS, user, menu: MENU };
};

export const SALES = signedIn("営業事務 A", "営業事務");
export const ACCOUNTING = signedIn("経理 B", "経理");
export const APPROVER = signedIn("経理の課長 C", "経理の課長");

export const noop = () => {};

/** 見本の行の文字列を区分の値に絞って、状態の印で出す（区分に無ければ文字のまま） */
export function OrderLineMark({ value }: { value: string }) {
  const status = statusValue("受注明細", value);
  return status ? <StatusMark kind="受注明細" status={status} /> : value;
}
