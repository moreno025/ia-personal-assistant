import { texts } from "@/lib/texts";

/** Days are text such as 2026-12-31. UTC avoids the changes of hour of the device. */
const toDate = (day: string) => new Date(`${day}T00:00:00Z`);

const format = (options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat(texts.language, { ...options, timeZone: "UTC" });

const WEEKDAY = format({ weekday: "long" });
const NUMBER = format({ day: "numeric" });
const SHORT = format({ day: "numeric", month: "long" });
const COMPLETE = format({ weekday: "long", day: "numeric", month: "long" });
const WITH_YEAR = format({
  weekday: "long",
  day: "numeric",
  month: "long",
  year: "numeric",
});

export function addDays(day: string, days: number): string {
  const date = toDate(day);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

export function mondayOf(day: string): string {
  return addDays(day, -((toDate(day).getUTCDay() + 6) % 7));
}

/** Name of the day next to today, or its day of the week. */
export function nameOfDay(day: string, today: string): string {
  if (day === today) return texts.agenda.today;
  if (day === addDays(today, 1)) return texts.agenda.tomorrow;
  if (day === addDays(today, -1)) return texts.agenda.yesterday;
  return WEEKDAY.format(toDate(day));
}

export function describeDay(day: string, today: string): string {
  const sameYear = day.slice(0, 4) === today.slice(0, 4);
  return (sameYear ? COMPLETE : WITH_YEAR).format(toDate(day));
}

export function describeWeek(day: string): string {
  const monday = mondayOf(day);
  const sunday = addDays(monday, 6);
  const sameMonth = monday.slice(0, 7) === sunday.slice(0, 7);
  return texts.agenda.week(
    (sameMonth ? NUMBER : SHORT).format(toDate(monday)),
    SHORT.format(toDate(sunday)),
  );
}
