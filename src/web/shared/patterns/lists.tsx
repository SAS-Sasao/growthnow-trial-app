// 一覧を持つ型（PT-01〜05・11・12）。slots は ui-parts.yaml の patterns のとおり。省ける口は、渡さなければ区画ごと出ない
import { useContext, useId, type ReactNode } from "react";
import { SectionTabs, TabPanel, type SectionTabsProps } from "../parts/SectionTabs";
import type { TargetTabsProps } from "../parts/TargetTabs";
import { WorkingContext } from "../parts/working";
import styles from "./lists.module.css";
import { PageFrame, Zone, type FrameProps } from "./PageFrame";

interface ListSlots {
  search: ReactNode;
  list: ReactNode;
}

/** 別の 1 件を読む間も、探す条件は打てる（読み終わっても中身が替わらない）。操作の途中は今までどおり直せない */
function Conditions({ children }: { children: ReactNode }) {
  const now = useContext(WorkingContext);
  return <WorkingContext.Provider value={now === "reading" ? "" : now}>{children}</WorkingContext.Provider>;
}

/** 検索条件の下に一覧を置き、残りの高さを一覧に渡す */
function SearchAndList({ search, list }: ListSlots) {
  return (
    <>
      <section aria-label="検索条件" className={styles.area}>
        <Conditions>{search}</Conditions>
      </section>
      <section aria-label="一覧" className={`${styles.area} ${styles.list}`}>
        {list}
      </section>
    </>
  );
}

/** 左に検索条件と一覧、右に登録の欄。欄が無ければ左が幅の全部を使う */
function ListWithPane({ search, list, detail }: ListSlots & { detail?: ReactNode }) {
  return (
    <div className={styles.split}>
      <div className={styles.column}>
        <SearchAndList search={search} list={list} />
      </div>
      {detail && (
        <section aria-label="選んだ 1 件" className={styles.pane} data-names="left">
          {detail}
        </section>
      )}
    </div>
  );
}

/** PT-01 検索と一覧。view は、行を選んだときに条件と一覧の右へ重ねる見るだけの欄（ViewPane） */
export function SearchListPage({
  search,
  list,
  view,
  extra,
  ...frame
}: FrameProps & ListSlots & { view?: ReactNode; extra?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-01">
      <div className={styles.stack}>
        <SearchAndList search={search} list={list} />
        {view}
      </div>
      <Zone name="追加の内容">{extra}</Zone>
    </PageFrame>
  );
}

/** PT-02 検索と一覧と選んだ 1 件 */
export function SearchDetailPage({ search, list, detail, ...frame }: FrameProps & ListSlots & { detail?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-02">
      <ListWithPane search={search} list={list} detail={detail} />
    </PageFrame>
  );
}

/** PT-03 検索と一覧と一括の操作 */
export function BulkListPage({ search, list, bulk, ...frame }: FrameProps & ListSlots & { bulk?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-03">
      <SearchAndList search={search} list={list} />
      <Zone name="まとめて操作">{bulk}</Zone>
    </PageFrame>
  );
}

/** PT-04 対象を切り替える一覧。タブは検索条件の区画の上に続けて置く */
export function TabbedListPage({ tabs, search, list, ...frame }: FrameProps & ListSlots & { tabs: TargetTabsProps }) {
  const id = useId();
  const nameOf = (value: string) => tabs.items.find((item) => item.value === value)?.label ?? "";
  const sectionTabs: SectionTabsProps = {
    id,
    label: "対象",
    tabs: tabs.items.map(({ label }) => ({ name: label })),
    current: nameOf(tabs.value),
    onSelect: (name) => {
      const next = tabs.items.find((item) => item.label === name);
      if (next) tabs.onChange(next.value);
    },
  };
  return (
    <PageFrame {...frame} sectionTabs={sectionTabs} pattern="PT-04">
      <div className={styles.tabbed}>
        <div className={styles.tabbar}>
          <SectionTabs {...sectionTabs} />
        </div>
        {tabs.items.map(({ value, label }) => (
          <TabPanel key={value} tabs={id} name={label} current={nameOf(tabs.value)}>
            {value === tabs.value && (
              <div className={styles.stack}>
                <SearchAndList search={search} list={list} />
              </div>
            )}
          </TabPanel>
        ))}
      </div>
    </PageFrame>
  );
}

/** PT-05 帳票の出力 */
export function ReportPage({
  report,
  search,
  preview,
  ...frame
}: FrameProps & { report: ReactNode; search: ReactNode; preview?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-05">
      <Zone name="帳票を選ぶ">{report}</Zone>
      <Zone name="検索条件">{search}</Zone>
      <Zone name="見本">{preview}</Zone>
    </PageFrame>
  );
}

/** PT-11 取込エラーの再処理 */
export function ReprocessPage({
  search,
  list,
  detail,
  reason,
  ...frame
}: FrameProps & ListSlots & { detail?: ReactNode; reason?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-11">
      <ListWithPane search={search} list={list} detail={detail} />
      <Zone name="理由">{reason}</Zone>
    </PageFrame>
  );
}

/** PT-12 承認 */
export function ApprovalPage({ search, list, detail, ...frame }: FrameProps & ListSlots & { detail?: ReactNode }) {
  return (
    <PageFrame {...frame} pattern="PT-12">
      <ListWithPane search={search} list={list} detail={detail} />
    </PageFrame>
  );
}
