// SC-35 営業日カレンダー登録。年と物流センターを選んで暦を出し、月ごとに直してまとめて保存する。
// 営業日カレンダーは情報システム部、センター稼働日は物流センターの事務が直せる（DC-121）
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import {
  FieldGrid,
  MasterEntryPage,
  Message,
  Section,
  SelectField,
  TableSkeleton,
  TargetTabs,
  TextField,
  message,
  todayJst,
  useSubmitOnce,
  type Action,
} from "../../../../shared";
import { useDirty } from "../../../../shared/app/dirty";
import { useDiscardConfirm } from "../../../../shared/app/discard";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import { useFailure, type ScreenText } from "../../../../shared/app/failure";
import { useNotify } from "../../../../shared/app/notify";
import { useMe } from "../../../../shared/app/session";
import {
  NO_EDITS,
  keepCalendarEdits,
  readCalendar,
  saveBusiness,
  saveCenter,
  type Calendar,
  type CalendarEdits,
} from "./calendarData";
import { BusinessSection, CenterSection } from "./CalendarSections";
import { optionsOf, useCodes } from "./masterCodes";

const NOT_REGISTERED = "この年の暦はまだ登録されていません。既定の営業日を出しています。違う日を直して保存してください";
const TEXTS: Readonly<Record<string, ScreenText>> = { MASTER_NOT_FOUND: message("MSG-C22", { 対象: "物流センター" }) };
const NOTHING_CHANGED = "変えた日がありません。";
const MONTHS = Array.from({ length: 12 }, (_, i) => i + 1);

const yearError = (value: string) => (/^[2-9]\d{3}$/.test(value) ? undefined : "西暦 4 桁で入れてください。");

/** 出している暦と入れかけ */
function useCalendar(onError: (error: unknown) => void) {
  const [calendar, setCalendar] = useState<Calendar | null>(null);
  const [edits, setEdits] = useState<CalendarEdits>(NO_EDITS);
  const [loading, setLoading] = useState(false);
  const turn = useRef(0);

  /** keep は読み直し（入れかけを残す） */
  const load = async (year: number, center: string, keep = false) => {
    const asked = ++turn.current;
    setLoading(true);
    try {
      const found = await readCalendar(year, center);
      if (asked !== turn.current) return;
      setCalendar(found);
      setEdits((now) => (keep ? keepCalendarEdits(now, found) : NO_EDITS));
    } catch (error) {
      if (asked !== turn.current) return;
      if (!keep) setCalendar(null);
      onError(error);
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
  const report = (error: unknown) => failure.report(error, { load: true, texts: TEXTS });
  const me = useMe();
  const editsBusiness = me.roles.includes("IT_ADMIN");
  const editsCenter = me.roles.includes("LOGISTICS");
  const centers = useCodes("distribution-centers");
  const { calendar, edits, setEdits, loading, load } = useCalendar(report);
  const [year, setYear] = useState(() => String(Number(todayJst().slice(0, 4)) + 1));
  const [center, setCenter] = useState("");
  const [month, setMonth] = useState(1);
  const act = useSubmitOnce((run: () => Promise<void>) => run());
  const businessChanged = Object.keys(edits.business).length > 0;
  const centerChanged = Object.keys(edits.center).length > 0;
  const dirty = businessChanged || centerChanged;
  useDirty(dirty);
  const discard = useDiscardConfirm(dirty);

  // 開いたときは来年の、一覧の先頭の物流センターの暦を出す
  const started = useRef(false);
  useEffect(() => {
    if (started.current || centers.length === 0) return;
    started.current = true;
    setCenter(centers[0].code);
    void load(Number(year), centers[0].code);
  }, [centers]);

  const show = () => {
    failure.clear();
    if (yearError(year) || center === "") {
      failure.invalid();
      return;
    }
    discard.guard({ confirmLabel: "捨てて出す", cancelLabel: "出さない" }, () => void load(Number(year), center));
  };

  const save = (call: (shown: Calendar) => Promise<unknown>, part: keyof CalendarEdits) => {
    if (!calendar) return;
    void act.submit(async () => {
      failure.clear();
      try {
        await call(calendar);
        notify({ kind: "完了", text: message("MSG-C14", { 対象: "暦" }).text });
        setEdits((now) => ({ ...now, [part]: {} }));
        await load(calendar.year, calendar.center, true);
      } catch (error) {
        failure.report(error, { texts: TEXTS });
      }
    });
  };

  const actions: Action[] = [];
  if (editsBusiness) {
    actions.push({
      id: "business",
      kind: "primary",
      label: "営業日カレンダーを保存",
      busy: act.busy,
      disabledReason: businessChanged ? undefined : NOTHING_CHANGED,
      onClick: () => save((shown) => saveBusiness(shown, edits), "business"),
    });
  }
  if (editsCenter) {
    actions.push({
      id: "center",
      kind: editsBusiness ? "normal" : "primary",
      label: "センター稼働日を保存",
      busy: act.busy,
      disabledReason: centerChanged ? undefined : NOTHING_CHANGED,
      onClick: () => save((shown) => saveCenter(shown, edits), "center"),
    });
  }
  actions.push({
    id: "menu",
    kind: "back",
    label: "メニューに戻る",
    onClick: () => navigate("/menu"),
    confirm: dirty ? { message: message("MSG-C12").text, confirmLabel: "捨てて戻る", cancelLabel: "戻らない" } : undefined,
  });

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  const unregistered = calendar !== null && [...calendar.business.values()].every((d) => d.is_default);
  const centerName = centers.find((c) => c.code === calendar?.center)?.name ?? calendar?.center ?? "";
  const changedMonths = new Set([...Object.keys(edits.business), ...Object.keys(edits.center)].map((d) => Number(d.slice(5, 7))));
  const section = calendar && { calendar, month, edits, onEdit: setEdits };

  return (
    <>
      <MasterEntryPage
        title="営業日カレンダー登録"
        alerts={failure.notice(() => {
          if (calendar) {
            failure.clear();
            void load(calendar.year, calendar.center, true);
          }
        })}
        actions={actions}
        sections={
          <>
            <Section title="対象の年">
              <FieldGrid>
                <TextField label="年" required code maxLength={4} inputMode="numeric" check={yearError} value={year} onChange={setYear} />
                <SelectField label="物流センター" required placeholder="選んでください" options={optionsOf(centers, center)}
                  value={center} onChange={setCenter} />
              </FieldGrid>
              <div>
                <button type="button" onClick={show}>
                  暦を出す
                </button>
              </div>
            </Section>
            {loading && !calendar && <TableSkeleton />}
            {section && (
              <>
                {unregistered && <Message kind="情報" text={NOT_REGISTERED} />}
                <TargetTabs
                  items={MONTHS.map((m) => ({ value: String(m), label: changedMonths.has(m) ? `${m}月（変更あり）` : `${m}月` }))}
                  value={String(month)}
                  onChange={(value) => setMonth(Number(value))}
                />
                <BusinessSection {...section} editable={editsBusiness} />
                <CenterSection {...section} editable={editsCenter} centerName={centerName} />
              </>
            )}
          </>
        }
      />
      {discard.dialog}
    </>
  );
}
