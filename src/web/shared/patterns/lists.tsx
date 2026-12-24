// 一覧を持つ型（PT-01〜05・11・12）。slots は ui-parts.yaml の patterns のとおり。省ける口は、渡さなければ区画ごと出ない
import type { ReactNode } from "react";
import { TargetTabs, type TargetTabsProps } from "../parts/TargetTabs";
import { PageFrame, Zone, type FrameProps } from "./PageFrame";

interface ListSlots {
  search: ReactNode;
  list: ReactNode;
}

/** PT-01 検索と一覧 */
export function SearchListPage({ search, list, extra, ...frame }: FrameProps & ListSlots & { extra?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-01">
      <Zone name="検索条件">{search}</Zone>
      <Zone name="一覧">{list}</Zone>
      <Zone name="追加の内容">{extra}</Zone>
    </PageFrame>
  );
}

/** PT-02 検索と一覧と選んだ 1 件 */
export function SearchDetailPage({ search, list, detail, ...frame }: FrameProps & ListSlots & { detail?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-02">
      <Zone name="検索条件">{search}</Zone>
      <Zone name="一覧">{list}</Zone>
      <Zone name="選んだ 1 件">{detail}</Zone>
    </PageFrame>
  );
}

/** PT-03 検索と一覧と一括の操作 */
export function BulkListPage({ search, list, bulk, ...frame }: FrameProps & ListSlots & { bulk?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-03">
      <Zone name="検索条件">{search}</Zone>
      <Zone name="一覧">{list}</Zone>
      <Zone name="まとめて操作">{bulk}</Zone>
    </PageFrame>
  );
}

/** PT-04 対象を切り替える一覧 */
export function TabbedListPage({ tabs, search, list, ...frame }: FrameProps & ListSlots & { tabs: TargetTabsProps }) {
  return (
    <PageFrame {...frame} pattern="PT-04">
      <Zone name="対象の切り替え">
        <TargetTabs {...tabs} />
      </Zone>
      <Zone name="検索条件">{search}</Zone>
      <Zone name="一覧">{list}</Zone>
    </PageFrame>
  );
}

/** PT-05 帳票の出力 */
export function ReportPage({ report, search, preview, ...frame }: FrameProps & { report: ReactNode; search: ReactNode; preview?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-05">
      <Zone name="帳票を選ぶ">{report}</Zone>
      <Zone name="検索条件">{search}</Zone>
      <Zone name="見本">{preview}</Zone>
    </PageFrame>
  );
}

/** PT-11 取込エラーの再処理 */
export function ReprocessPage({ search, list, detail, reason, ...frame }: FrameProps & ListSlots & { detail?: ReactNode; reason?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-11">
      <Zone name="検索条件">{search}</Zone>
      <Zone name="一覧">{list}</Zone>
      <Zone name="選んだ 1 件">{detail}</Zone>
      <Zone name="理由">{reason}</Zone>
    </PageFrame>
  );
}

/** PT-12 承認 */
export function ApprovalPage({ search, list, detail, ...frame }: FrameProps & ListSlots & { detail?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-12">
      <Zone name="検索条件">{search}</Zone>
      <Zone name="一覧">{list}</Zone>
      <Zone name="選んだ 1 件">{detail}</Zone>
    </PageFrame>
  );
}
