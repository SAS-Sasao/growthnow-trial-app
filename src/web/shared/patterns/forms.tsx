// 伝票・登録・入口の型（PT-06〜10・13・14）。省ける口は、渡さなければ区画ごと出ない
import type { ReactNode } from "react";
import { MenuEntries } from "../parts/MenuEntries";
import { PageFrame, Zone, type FrameProps } from "./PageFrame";
import styles from "./forms.module.css";

/** PT-06 伝票型の登録 */
export function SlipEntryPage({
  header,
  lines,
  summary,
  ...frame
}: FrameProps & { header: ReactNode; lines: ReactNode; summary?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-06">
      <Zone name="伝票の見出し">{header}</Zone>
      <Zone name="明細">{lines}</Zone>
      <Zone name="合計と確認">{summary}</Zone>
    </PageFrame>
  );
}

/** PT-07 照会 */
export function SlipViewPage({ header, lines, ...frame }: FrameProps & { header: ReactNode; lines: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-07">
      <Zone name="伝票の見出し">{header}</Zone>
      <Zone name="明細">{lines}</Zone>
    </PageFrame>
  );
}

/** PT-08 マスタの登録 */
export function MasterEntryPage({ sections, ...frame }: FrameProps & { sections: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-08">
      <Zone name="登録の内容">{sections}</Zone>
    </PageFrame>
  );
}

/** PT-09 メニュー。入口は本体に出すので、左のメニューは持たない */
export function MenuPage({
  notices,
  headerTools,
  ...frame
}: FrameProps & { notices?: ReactNode; headerTools?: ReactNode }) {
  return (
    <PageFrame {...frame} headerTools={headerTools} pattern="PT-09" hideMenu>
      <div className={styles.menu}>
        <Zone name="知らせ">{notices}</Zone>
        <Zone name="業務の入口">
          <MenuEntries />
        </Zone>
      </div>
    </PageFrame>
  );
}

/** PT-10 ログイン。上の帯を出さず、入力の箱を画面の中央に置く。画面の名前（h1）は箱の見出しに置く */
export function LoginPage({
  entry,
  result,
  ...frame
}: Omit<FrameProps, "number"> & { entry: ReactNode; result?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-10" anonymous centered bare>
      <Zone name="入口" narrow>
        {entry}
      </Zone>
      <Zone name="結果" narrow>
        {result}
      </Zone>
    </PageFrame>
  );
}

/** PT-13 本人の入力 */
export function SelfEntryPage({
  sections,
  result,
  anonymous,
  ...frame
}: FrameProps & { sections: ReactNode; result?: ReactNode; anonymous?: boolean; ownNotice?: boolean }) {
  return (
    <PageFrame {...frame} anonymous={anonymous} pattern="PT-13" centered>
      <Zone name="入力" narrow>
        {sections}
      </Zone>
      <Zone name="結果" narrow>
        {result}
      </Zone>
    </PageFrame>
  );
}

/** PT-14 案内 */
export function GuidePage({
  guide,
  fill,
  ...frame
}: FrameProps & {
  guide: ReactNode;
  anonymous?: boolean;
  centered?: boolean;
  headerTools?: ReactNode;
  screenId?: string;
  fill?: boolean;
}) {
  return (
    <PageFrame {...frame} pattern="PT-14">
      <Zone name="案内" fill={fill}>
        {guide}
      </Zone>
    </PageFrame>
  );
}
