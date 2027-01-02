// SC-35 営業日カレンダー登録。年と物流センターを選んで暦を出し、月ごとに直してまとめて保存する。
// 営業日カレンダーは情報システム部、センター稼働日は物流センターの事務が直せる（DC-121）
import { useEffect, useId, useRef, useState } from "react";
import { useNavigate } from "react-router";
import {
  MasterEntryPage,
  SectionTabs,
  TabPanel,
  TableSkeleton,
  message,
  todayJst,
  useSubmitOnce,
  type Action,
  type SectionTabsProps,
} from "../../../../shared";
import { useDirty } from "../../../../shared/app/dirty";
import { backAction, useDiscardConfirm } from "../../../../shared/app/discard";
import { screenPath } from "../../../../shared/app/paths";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import { useFailure, type ScreenText } from "../../../../shared/app/failure";
import { useNotify } from "../../../../shared/app/notify";
import { useMe } from "../../../../shared/app/session";
import { first, saved } from "../../../../shared/screen/SectionTabs";
import {
  NO_EDITS,
  changedText,
  holdCalendar,
  keepCalendarEdits,
  readCalendar,
  saveBusiness,
  saveCenter,
  type Calendar,
  type CalendarEdits,
} from "./calendarData";
import { BusinessSection, CenterSection } from "./CalendarSections";
import { CalendarTarget } from "./CalendarTarget";
import styles from "./CalendarTarget.module.css";
import { optionsOf, useCodes } from "./masterCodes";
import { IT_ADMIN, LOGISTICS, hasRole } from "./masterRoles";

/** MSG-01（直せる人）と MSG-02（見るだけの人）。SC-35.yaml */
const NOT_REGISTERED = "この年の暦はまだ登録されていません。既定の営業日を出しています";
const NOT_REGISTERED_EDITOR = `${NOT_REGISTERED}。違う日を直して保存してください`;
const VIEW_ONLY = "この区画は見るだけです";
const BUSINESS = "営業日カレンダー";
const CENTER = "センター稼働日";
const TEXTS: Readonly<Record<string, ScreenText>> = { MASTER_NOT_FOUND: message("MSG-C22", { 対象: "物流センター" }) };
const NOTHING_CHANGED = "変えた日がありません。";

const yearError = (value: string) => (/^[2-9]\d{3}$/.test(value) ? undefined : "年は 2000〜9999 で入れてください。");

/** 出している暦と入れかけ */
function useCalendar() {
  const [calendar, setCalendar] = useState<Calendar | null>(null);
  const [edits, setEdits] = useState<CalendarEdits>(NO_EDITS);
  const [loading, setLoading] = useState(false);
  const turn = useRef(0);

  /** 読めなければ、出している暦と入れかけを残して、その失敗を返す。keep は保存した後と読み直し。drop の部分の入れかけだけを捨てる */
  const load = async (
    year: number,
    center: string,
    keep = false,
    drop: readonly (keyof CalendarEdits)[] = [],
  ): Promise<unknown> => {
    const asked = ++turn.current;
    setLoading(true);
    try {
      const found = await readCalendar(year, center);
      if (asked !== turn.current) return null;
      const kept = keep
        ? keepCalendarEdits({ ...edits, ...Object.fromEntries(drop.map((part) => [part, {}])) }, found)
        : NO_EDITS;
      setCalendar(calendar && keep ? holdCalendar(calendar, found, kept) : found);
      setEdits(kept);
      return null;
    } catch (error) {
      return asked === turn.current ? error : null;
    } finally {
      if (asked === turn.current) setLoading(false);
    }
  };

  return { calendar, edits, setEdits, loading, load };
}

export function BusinessCalendarScreen() {
  const navigate = useNavigate();
  const notify = useNotify();
  const failure = useFailure();
  /** 読めなければ知らせる。画面を開いたときのほかは、画面を替えずに窓で出す */
  const told = async (loading: Promise<unknown>, load = false) => {
    const error = await loading;
    if (error === null) return true;
    failure.report(error, { load, texts: TEXTS });
    return false;
  };
  const me = useMe();
  const tabs = useId();
  const centers = useCodes("distribution-centers");
  const { calendar, edits, setEdits, loading, load } = useCalendar();
  const [year, setYear] = useState(() => String(Number(todayJst().slice(0, 4)) + 1));
  const [center, setCenter] = useState("");
  const [month, setMonth] = useState(1);
  const [tab, setTab] = useState(() => first({ screen: "SC-35", roles: me.roles }));
  const [checked, setChecked] = useState(false);
  /** 保存に失敗した操作（ボタンの名前）。読み直すと、この操作が保存するタブの入れかけだけを捨てる */
  const [failed, setFailed] = useState("");
  const act = useSubmitOnce((run: () => Promise<unknown>) => run());

  const parts = [
    { tab: BUSINESS, part: "business" as const, editable: hasRole(me.roles, IT_ADMIN), put: saveBusiness },
    { tab: CENTER, part: "center" as const, editable: hasRole(me.roles, LOGISTICS), put: saveCenter },
  ].map((p) => ({ ...p, changed: changedText(edits[p.part]) }));
  const open = parts.find((p) => p.tab === tab) ?? parts[0];
  const changed = parts.filter((p) => p.changed !== "").map((p) => p.tab);
  const dirty = changed.length > 0;
  useDirty(dirty);
  const discard = useDiscardConfirm(dirty);

  // 開いたときは来年の、一覧の先頭の物流センターの暦を出す
  const started = useRef(false);
  useEffect(() => {
    if (started.current || centers.length === 0) return;
    started.current = true;
    setCenter(centers[0].code);
    void told(load(Number(year), centers[0].code), true);
  }, [centers]);

  const errors = { year: yearError(year), center: center === "" ? "物流センターを選んでください。" : undefined };
  const show = () => {
    failure.clear();
    if (errors.year || errors.center) {
      setChecked(true);
      failure.invalid();
      return;
    }
    discard.guard(() => void act.submit(() => told(load(Number(year), center))));
  };

  /** 操作が保存するタブだけを最新に替え、ほかのタブの入れかけは残す */
  const refresh = (at: Calendar, action: string, result: "ok" | "reload") => {
    const { refresh: done } = saved({ dirty: changed, action, result });
    return load(
      at.year,
      at.center,
      true,
      parts.filter((p) => done.includes(p.tab)).map((p) => p.part),
    );
  };

  const action = `${open.tab}を保存`;
  const save = () => {
    if (!calendar) return;
    void act.submit(async () => {
      failure.clear();
      setFailed("");
      try {
        await open.put(calendar, edits);
        const error = await refresh(calendar, action, "ok");
        const done = { text: message("MSG-C14", { 対象: "暦" }).text, target: `${calendar.year} 年の${open.tab}` };
        if (error === null) notify({ kind: "完了", ...done });
        else failure.unread(error, done);
      } catch (error) {
        setFailed(action);
        failure.report(error, { texts: TEXTS });
      }
    });
  };

  // 帯に出すのは、開いているタブの操作だけ
  const actions: Action[] = [];
  if (open.editable) {
    actions.push({
      id: open.part,
      kind: "primary",
      label: action,
      short: "保存",
      busy: act.busy,
      disabledReason: open.changed ? undefined : NOTHING_CHANGED,
      onClick: save,
    });
  }
  actions.push(backAction("メニューに戻る", changed, () => navigate(screenPath("SC-14"))));

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  const unregistered = calendar !== null && [...calendar.business.values()].every((d) => d.is_default);
  const centerName = centers.find((c) => c.code === calendar?.center)?.name ?? calendar?.center ?? "";
  const section = calendar && { calendar, month, edits, onEdit: setEdits };

  const sectionTabs: SectionTabsProps = {
    id: tabs,
    label: "暦の区画",
    tabs: parts.map((p) => ({ name: p.tab, input: p.changed !== "", disabled: calendar === null })),
    current: tab,
    onSelect: setTab,
  };

  return (
    <>
      <MasterEntryPage
        title="営業日カレンダー登録"
        sectionTabs={sectionTabs}
        actions={actions}
        keys={{ search: show }}
        tip={open.editable ? open.changed || undefined : VIEW_ONLY}
        sections={
          <>
            <CalendarTarget
              year={year}
              center={center}
              centers={optionsOf(centers, center)}
              errors={checked ? errors : {}}
              shownYear={calendar?.year}
              month={month}
              onYear={setYear}
              onCenter={setCenter}
              onLeave={() => centers.length > 0 && setChecked(true)}
              onShow={show}
              onMonth={setMonth}
              onReload={
                calendar && failure.stale
                  ? () => {
                      void act.submit(async () => {
                        if (await told(refresh(calendar, failed, "reload"))) failure.clear();
                      });
                    }
                  : undefined
              }
            />
            {loading && !calendar && <TableSkeleton />}
            {section && (
              <section className={styles.sheet} aria-label="暦" data-sheet="">
                <SectionTabs
                  {...sectionTabs}
                  note={unregistered && (open.editable ? NOT_REGISTERED_EDITOR : NOT_REGISTERED)}
                />
                {parts.map((p) => (
                  <TabPanel key={p.part} tabs={tabs} name={p.tab} current={tab}>
                    <div className={styles.calendar}>
                      {p.part === "business" ? (
                        <BusinessSection {...section} editable={p.editable} />
                      ) : (
                        <CenterSection {...section} editable={p.editable} centerName={centerName} />
                      )}
                    </div>
                  </TabPanel>
                ))}
              </section>
            )}
          </>
        }
      />
      {discard.dialog}
    </>
  );
}
