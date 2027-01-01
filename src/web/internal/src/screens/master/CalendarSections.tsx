// SC-35 の暦の表（営業日カレンダー・センター稼働日）。直せない役割には見るだけで出す
import { CalendarTable, CheckField, TextField, formatDate, type CalendarColumn } from "../../../../shared";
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
import styles from "./CalendarTarget.module.css";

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

  const columns: CalendarColumn[] = [
    {
      key: "business",
      header: "営業日",
      width: 56,
      render: (date) => (
        <CheckField
          label=""
          inputProps={{ "aria-label": `${formatDate(date)} 営業日` }}
          disabled={!editable}
          checked={valueOf(date).business}
          // 営業日は祝日ではないので、祝日名を消す
          onChange={(business) => set(date, { business, holidayName: business ? "" : valueOf(date).holidayName })}
        />
      ),
    },
    {
      key: "holiday",
      header: "祝日名",
      render: (date) =>
        editable ? (
          <TextField
            label={`${formatDate(date)} の祝日名`}
            hideLabel
            maxLength={40}
            value={valueOf(date).holidayName}
            // 祝日名は休みの日だけが持つので、営業日に入れたら休みにする
            onChange={(holidayName) => set(date, { business: valueOf(date).business && holidayName === "", holidayName })}
          />
        ) : (
          <span className={styles.value}>{valueOf(date).holidayName}</span>
        ),
    },
    {
      key: "default",
      header: "既定",
      width: 48,
      render: (date) => {
        const registered = calendar.business.get(date)?.is_default === false && !(date in edits.business);
        return !registered && isDefaultBusiness(date, valueOf(date)) ? "既定" : "";
      },
    },
  ];

  return (
    <CalendarTable
      caption={`営業日カレンダー ${calendar.year}年${month}月`}
      year={calendar.year}
      month={month}
      columns={columns}
      isOff={(date) => !valueOf(date).business}
      isChanged={(date) => date in edits.business}
    />
  );
}

export function CenterSection({ calendar, month, edits, onEdit, editable, centerName }: CalendarSectionProps & { centerName: string }) {
  const valueOf = (date: string) => edits.center[date] ?? loadedOperating(calendar, date);

  const columns: CalendarColumn[] = [
    {
      key: "operating",
      header: "稼働",
      render: (date) => (
        <CheckField
          label="稼働"
          inputProps={{ "aria-label": `${formatDate(date)} 稼働` }}
          disabled={!editable}
          checked={valueOf(date)}
          onChange={(operating) => onEdit(editCenter(edits, calendar, date, operating))}
        />
      ),
    },
    {
      key: "default",
      header: "既定",
      width: 64,
      render: (date) => {
        const registered = calendar.centerDays.get(date)?.is_default === false && !(date in edits.center);
        return !registered && defaultOperating(calendar, date) === valueOf(date) ? "既定" : "";
      },
    },
  ];

  return (
    <CalendarTable
      caption={`センター稼働日 ${calendar.year}年${month}月 ${centerName}`}
      year={calendar.year}
      month={month}
      columns={columns}
      isOff={(date) => !valueOf(date)}
      isChanged={(date) => date in edits.center}
    />
  );
}
