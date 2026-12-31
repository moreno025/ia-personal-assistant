import type { Texts } from "@/lib/texts";

/** Days are text such as 2026-12-31. UTC avoids the changes of hour of the device. */
const toDate = (day: string) => new Date(`${day}T00:00:00Z`);

const FORMATS = {
  weekday: { weekday: "long" },
  number: { day: "numeric" },
  short: { day: "numeric", month: "long" },
  complete: { weekday: "long", day: "numeric", month: "long" },
  withYear: { weekday: "long", day: "numeric", month: "long", year: "numeric" },
} satisfies Record<string, Intl.DateTimeFormatOptions>;

const created = new Map<string, Intl.DateTimeFormat>();

function write(day: string, name: keyof typeof FORMATS, { locale }: Texts) {
  const key = `${locale} ${name}`;
  let format = created.get(key);
  if (!format) {
    format = new Intl.DateTimeFormat(locale, {
      ...FORMATS[name],
      timeZone: "UTC",
    });
    created.set(key, format);
  }
  return format.format(toDate(day));
}

export function addDays(day: string, days: number): string {
  const date = toDate(day);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

export function mondayOf(day: string): string {
  return addDays(day, -((toDate(day).getUTCDay() + 6) % 7));
}

/** Name of the day next to today, or its day of the week. */
export function nameOfDay(day: string, today: string, texts: Texts): string {
  if (day === today) return texts.agenda.today;
  if (day === addDays(today, 1)) return texts.agenda.tomorrow;
  if (day === addDays(today, -1)) return texts.agenda.yesterday;
  return write(day, "weekday", texts);
}

export function describeDay(day: string, today: string, texts: Texts): string {
  const sameYear = day.slice(0, 4) === today.slice(0, 4);
  return write(day, sameYear ? "complete" : "withYear", texts);
}

export function describeWeek(day: string, texts: Texts): string {
  const monday = mondayOf(day);
  const sunday = addDays(monday, 6);
  const sameMonth = monday.slice(0, 7) === sunday.slice(0, 7);
  return texts.agenda.week(
    write(monday, sameMonth ? "number" : "short", texts),
    write(sunday, "short", texts),
  );
}
