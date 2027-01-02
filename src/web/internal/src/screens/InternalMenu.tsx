// SC-14 メニュー（社内）。入口は使える画面だけ（共有の土台が /me の screens で絞る）。知らせは件数があるものだけ
import { useEffect, useRef, useState } from "react";
import { NoticeCounts, type NoticeCount } from "../../../shared";
import { request } from "../../../shared/app/api";
import { MenuScreen } from "../../../shared/app/MenuScreen";
import { screenPath } from "../../../shared/app/paths";
import { useMe } from "../../../shared/app/session";
import * as MenuRows from "../../../shared/screen/MenuRows";
import type { MenuNotices } from "../../../shared/app/types";

export const INTERNAL_MENU = [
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
    label: "在庫と回収",
    items: [
      { screenId: "SC-03", label: "在庫照会" },
      { screenId: "SC-19", label: "預託在庫消費一覧" },
      { screenId: "SC-28", label: "消費報告確認" },
      { screenId: "SC-27", label: "棚卸差登録" },
      { screenId: "SC-26", label: "引き上げ登録" },
      { screenId: "SC-05", label: "回収対象検索" },
    ],
  },
  {
    label: "請求",
    items: [
      { screenId: "SC-20", label: "請求書検索・一覧" },
      { screenId: "SC-12", label: "入金消込" },
      { screenId: "SC-36", label: "請求書発行元設定" },
    ],
  },
  {
    label: "帳票とマスタ",
    items: [
      { screenId: "SC-10", label: "帳票出力" },
      { screenId: "SC-21", label: "マスタ一覧" },
    ],
  },
  {
    label: "管理",
    items: [
      { screenId: "SC-22", label: "利用者・権限管理" },
      { screenId: "SC-23", label: "操作記録照会" },
      { screenId: "SC-30", label: "送信エラー一覧" },
      { screenId: "SC-35", label: "営業日カレンダー登録" },
    ],
  },
  {
    label: "本人",
    items: [
      { screenId: "SC-32", label: "パスワード変更" },
      { screenId: "SC-34", label: "ヘルプ・問合せ窓口" },
    ],
  },
] as const;

/** 知らせの件数を読む役割（SC-14 の画面を開く。営業・営業事務・経理課長・情報システム・営業所長） */
const NOTICE_ROLES = ["SALES", "SALES_ADMIN", "ACCOUNTING_MANAGER", "IT_ADMIN", "BRANCH_MANAGER"];

const NOTICES: readonly { key: keyof MenuNotices; screenId: string; label: string; text: (count: string) => string }[] =
  [
    {
      key: "pending_holds",
      screenId: "SC-09",
      label: "承認待ちの保留の受注",
      text: (n) => `承認待ちの保留の受注が ${n} 件あります`,
    },
    {
      key: "overdue_holds",
      screenId: "SC-16",
      label: "2 営業日たった保留の受注",
      text: (n) => `承認されないまま 2 営業日たった保留の受注が ${n} 件あります`,
    },
    {
      key: "import_errors",
      screenId: "SC-24",
      label: "取り込めなかった注文",
      text: (n) => `取り込めなかった注文が ${n} 件あります`,
    },
    {
      key: "send_errors",
      screenId: "SC-30",
      label: "送れなかった連携",
      text: (n) => `送れなかった連携が ${n} 件あります`,
    },
    {
      key: "expiring_licenses",
      screenId: "SC-21",
      label: "販売許可の期限が近い医療機関",
      text: (n) => `販売許可の期限が近いか切れた医療機関が ${n} 件あります`,
    },
    {
      key: "short_expiry_consignments",
      screenId: "SC-03",
      label: "使用期限が近い預託在庫",
      text: (n) => `使用期限まで 90 日を切った預託在庫が ${n} 件あります`,
    },
  ];

/** 件数から開くときに、行き先の画面へ渡す条件 */
const QUERIES: Partial<Record<keyof MenuNotices, string>> = { expiring_licenses: "?license=expiring" };

export function InternalMenu({ built }: { built: readonly string[] }) {
  const me = useMe();
  const [counts, setCounts] = useState<MenuNotices | null>(null);
  const started = useRef(false);
  const asks = me.roles.some((role) => NOTICE_ROLES.includes(role));

  useEffect(() => {
    if (!asks || started.current) return;
    started.current = true;
    // 読めないときは知らせを出さない（入口は使える）
    request<MenuNotices>("/api/internal/menu-notices").then(setCounts, () => {});
  }, [asks]);

  // 行き先の画面が準備中のときは、件数だけを出して押せなくする（SC-14）
  const items: NoticeCount[] = NOTICES.flatMap(({ key, screenId, label, text }) =>
    MenuRows.notices({ notices: [{ screen: screenId, count: counts?.[key] ?? 0 }], built }).map(({ count, ready }) => ({
      label,
      count,
      to: ready ? screenPath(screenId) + (QUERIES[key] ?? "") : null,
      kind: "注意" as const,
      text: text(count.toLocaleString("ja-JP")),
    })),
  );

  return (
    <MenuScreen
      menu={INTERNAL_MENU}
      built={built}
      notices={items.length > 0 ? <NoticeCounts title="知らせ" items={items} /> : undefined}
    />
  );
}
