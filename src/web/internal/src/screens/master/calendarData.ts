// SC-35 の暦の値と、API の呼び出し（API-107〜109）。入れかけは「変えた日」だけを持ち、読んだ値と同じに戻した日は外す
import { dayOfWeek } from "../../../../shared/parts/CalendarTable";
import { request } from "../../../../shared/app/api";

export interface BusinessDay {
  calendar_date: string;
  is_business_day: boolean;
  holiday_name?: string | null;
  version?: number;
  is_default: boolean;
  /** 版は、ほかの人の直しと重なる前の物 */
  held?: boolean;
}

export interface CenterDay {
  calendar_date: string;
  is_operating: boolean;
  version?: number;
  is_default: boolean;
  /** 版は、ほかの人の直しと重なる前の物 */
  held?: boolean;
}

export interface Calendar {
  year: number;
  center: string;
  business: ReadonlyMap<string, BusinessDay>;
  centerDays: ReadonlyMap<string, CenterDay>;
}

export interface BusinessValue {
  business: boolean;
  holidayName: string;
  /** 祝日名を入れたために休みになった日。祝日名を消すと営業日に戻す。送らない */
  byHoliday?: boolean;
}

/** 日ごとの入れかけ */
export interface CalendarEdits {
  business: Readonly<Record<string, BusinessValue>>;
  center: Readonly<Record<string, boolean>>;
}

export const NO_EDITS: CalendarEdits = { business: {}, center: {} };

const CALENDAR = "/api/internal/business-calendar";

export async function readCalendar(year: number, center: string): Promise<Calendar> {
  const found = await request<{ days: BusinessDay[]; center_operating_days: CenterDay[] }>(CALENDAR, {
    query: { year, center_code: center },
  });
  const byDate = <T extends { calendar_date: string }>(days: readonly T[]) =>
    new Map(days.map((d) => [d.calendar_date, d]));
  return { year, center, business: byDate(found.days), centerDays: byDate(found.center_operating_days) };
}

const isWeekend = (date: string) => dayOfWeek(date) === 0 || dayOfWeek(date) === 6;

export const loadedBusiness = (calendar: Calendar, date: string): BusinessValue => {
  const day = calendar.business.get(date);
  return { business: day?.is_business_day ?? !isWeekend(date), holidayName: day?.holiday_name ?? "" };
};

export const loadedOperating = (calendar: Calendar, date: string): boolean =>
  calendar.centerDays.get(date)?.is_operating ?? false;

/** 祝日名は休みの日だけが持つので、営業日に入れたら休みにする。消したら、そのために休みになった日だけを営業日に戻す（DC-250） */
export function withHolidayName(value: BusinessValue, holidayName: string): BusinessValue {
  if (holidayName === "") return { business: value.business || value.byHoliday === true, holidayName };
  return { business: false, holidayName, byHoliday: value.business || value.byHoliday };
}

/** 登録の無い日の既定（DC-183） */
export const isDefaultBusiness = (date: string, value: BusinessValue) =>
  value.business === !isWeekend(date) && value.holidayName === "";

/**
 * 物流センターの稼働の既定（DC-183）。土曜はセンターの設定で、応答に既定の土曜が 1 日も無いと分からない（undefined）
 */
export function defaultOperating(calendar: Calendar, date: string): boolean | undefined {
  const day = dayOfWeek(date);
  if (day === 0) return false;
  if (day !== 6) return loadedBusiness(calendar, date).business;
  return [...calendar.centerDays.values()].find((d) => d.is_default && dayOfWeek(d.calendar_date) === 6)?.is_operating;
}

function without<T>(record: Readonly<Record<string, T>>, key: string): Record<string, T> {
  const next = { ...record };
  delete next[key];
  return next;
}

export function editBusiness(
  edits: CalendarEdits,
  calendar: Calendar,
  date: string,
  value: BusinessValue,
): CalendarEdits {
  const saved = loadedBusiness(calendar, date);
  const same = saved.business === value.business && saved.holidayName === value.holidayName;
  return { ...edits, business: same ? without(edits.business, date) : { ...edits.business, [date]: value } };
}

export function editCenter(edits: CalendarEdits, calendar: Calendar, date: string, operating: boolean): CalendarEdits {
  const same = loadedOperating(calendar, date) === operating;
  return { ...edits, center: same ? without(edits.center, date) : { ...edits.center, [date]: operating } };
}

/** 変えた日の数と、その日のある月（変えた日 4 日（1 月））。変えた日が無ければ空 */
export function changedText(edits: Readonly<Record<string, unknown>>): string {
  const dates = Object.keys(edits);
  const months = [...new Set(dates.map((date) => Number(date.slice(5, 7))))].sort((a, b) => a - b);
  return dates.length > 0 ? `変えた日 ${dates.length} 日（${months.join("・")} 月）` : "";
}

/** 読み直した暦に、まだ違いのある入れかけを残す */
export function keepCalendarEdits(edits: CalendarEdits, calendar: Calendar): CalendarEdits {
  let next = NO_EDITS;
  for (const [date, value] of Object.entries(edits.business)) next = editBusiness(next, calendar, date, value);
  for (const [date, value] of Object.entries(edits.center)) next = editCenter(next, calendar, date, value);
  return next;
}

/** 変えた日の登録がほかの人の直しで変わっていたら、その日は直し始めたときの版のまま持つ（DC-253） */
function holdDays<T extends BusinessDay | CenterDay>(
  edited: object,
  before: ReadonlyMap<string, T>,
  found: ReadonlyMap<string, T>,
  valueOf: (day: T) => string,
) {
  return new Map(
    [...found].map(([date, day]) => {
      const old = before.get(date);
      const overlapped =
        date in edited && old && old.version !== day.version && (old.held || valueOf(old) !== valueOf(day));
      return [date, overlapped ? { ...day, version: old.version, held: true } : day];
    }),
  );
}

/** before は出していた暦、found は読み直した暦、edits は残す入れかけ */
export const holdCalendar = (before: Calendar, found: Calendar, edits: CalendarEdits): Calendar => ({
  ...found,
  business: holdDays(
    edits.business,
    before.business,
    found.business,
    (d) => `${d.is_business_day} ${d.holiday_name ?? ""}`,
  ),
  centerDays: holdDays(edits.center, before.centerDays, found.centerDays, (d) => String(d.is_operating)),
});

/** 既定に戻した日は登録を消し（delete_dates）、ほかは版を付けて送る。消すときは版を見ないので、重なった日（held）は消さずに送る。空の一覧は送らない */
function body<T>(days: T[], deletes: string[]) {
  return { days: days.length > 0 ? days : undefined, delete_dates: deletes.length > 0 ? deletes : undefined };
}

export function saveBusiness(calendar: Calendar, edits: CalendarEdits) {
  const days: object[] = [];
  const deletes: string[] = [];
  for (const [date, value] of Object.entries(edits.business)) {
    const saved = calendar.business.get(date);
    if (saved && !saved.held && !saved.is_default && isDefaultBusiness(date, value)) deletes.push(date);
    else {
      days.push({
        calendar_date: date,
        is_business_day: value.business,
        holiday_name: value.holidayName || null,
        version: saved?.version,
      });
    }
  }
  return request(CALENDAR, { method: "PUT", body: { year: calendar.year, ...body(days, deletes) } });
}

export function saveCenter(calendar: Calendar, edits: CalendarEdits) {
  const days: object[] = [];
  const deletes: string[] = [];
  for (const [date, operating] of Object.entries(edits.center)) {
    const saved = calendar.centerDays.get(date);
    if (saved && !saved.held && !saved.is_default && defaultOperating(calendar, date) === operating) deletes.push(date);
    else days.push({ calendar_date: date, is_operating: operating, version: saved?.version });
  }
  return request("/api/internal/center-operating-days", {
    method: "PUT",
    body: { center_code: calendar.center, ...body(days, deletes) },
  });
}
