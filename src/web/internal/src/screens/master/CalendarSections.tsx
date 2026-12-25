// SC-35 の区画の中身（営業日カレンダー・センター稼働日）。直せない役割には値の言葉だけを出す
import { CalendarTable, CheckField, Section, TextField, formatDate, type CalendarColumn } from "../../../../shared";
import {
  editBusiness,
  editCenter,
  isDefaultBusiness,
  loadedBusiness,
  loadedOperating,
  defaultOperating,
  type BusinessValue,
  type Calendar,
  type CalendarEdits,
} from "./calendarData";

export interface CalendarSectionProps {
  calendar: Calendar;
  month: number;
  edits: CalendarEdits;
  onEdit: (next: CalendarEdits) => void;
  editable: boolean;
}

export function BusinessSection({ calendar, month, edits, onEdit, editable }: CalendarSectionProps) {
  const valueOf = (date: string): BusinessValue => edits.business[date] ?? loadedBusiness(calendar, date);
  const set = (date: string, value: BusinessValue) => onEdit(editBusiness(edits, calendar, date, value));
  const wordOf = (date: string) => (valueOf(date).business ? "営業日" : "休み");

  const columns: CalendarColumn[] = [
    {
      key: "business",
      header: "営業日",
      render: (date) =>
        editable ? (
          <CheckField
            label={wordOf(date)}
            inputProps={{ "aria-label": `${formatDate(date)} 営業日` }}
            checked={valueOf(date).business}
            // 営業日は祝日ではないので、祝日名を消す
            onChange={(business) => set(date, { business, holidayName: business ? "" : valueOf(date).holidayName })}
          />
        ) : (
          wordOf(date)
        ),
    },
    {
      key: "holiday",
      header: "祝日名",
      render: (date) =>
        editable && !valueOf(date).business ? (
          <TextField
            label={`${formatDate(date)} の祝日名`}
            hideLabel
            maxLength={40}
            value={valueOf(date).holidayName}
            onChange={(holidayName) => set(date, { business: false, holidayName })}
          />
        ) : (
          valueOf(date).holidayName
        ),
    },
    {
      key: "default",
      header: "既定の印",
      render: (date) => {
        const registered = calendar.business.get(date)?.is_default === false && !(date in edits.business);
        return !registered && isDefaultBusiness(date, valueOf(date)) ? "既定" : "";
      },
    },
  ];

  return (
    <Section title="営業日カレンダー">
      <CalendarTable
        caption={`営業日カレンダー ${calendar.year}年${month}月`}
        year={calendar.year}
        month={month}
        columns={columns}
        isOff={(date) => !valueOf(date).business}
      />
    </Section>
  );
}

export function CenterSection({ calendar, month, edits, onEdit, editable, centerName }: CalendarSectionProps & { centerName: string }) {
  const valueOf = (date: string) => edits.center[date] ?? loadedOperating(calendar, date);
  const wordOf = (date: string) => (valueOf(date) ? "稼働" : "休み");

  const columns: CalendarColumn[] = [
    { key: "center", header: "物流センター", render: () => centerName },
    {
      key: "operating",
      header: "稼働",
      render: (date) =>
        editable ? (
          <CheckField
            label={wordOf(date)}
            inputProps={{ "aria-label": `${formatDate(date)} 稼働` }}
            checked={valueOf(date)}
            onChange={(operating) => onEdit(editCenter(edits, calendar, date, operating))}
          />
        ) : (
          wordOf(date)
        ),
    },
    {
      key: "default",
      header: "既定の印",
      render: (date) => {
        const registered = calendar.centerDays.get(date)?.is_default === false && !(date in edits.center);
        return !registered && defaultOperating(calendar, date) === valueOf(date) ? "既定" : "";
      },
    },
  ];

  return (
    <Section title="センター稼働日">
      <CalendarTable
        caption={`センター稼働日 ${calendar.year}年${month}月 ${centerName}`}
        year={calendar.year}
        month={month}
        columns={columns}
        isOff={(date) => !valueOf(date)}
      />
    </Section>
  );
}
