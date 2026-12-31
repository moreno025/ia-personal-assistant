import { expect, test } from "vitest";

import { textsFor } from "@/lib/texts";

import type { Task } from "./agenda";
import { addDays, describeDay, describeWeek, mondayOf, nameOfDay } from "./dates";
import { changesOf, emptyValues, type FormValues, toTask, valuesOf } from "./form";

const texts = textsFor("es");

const DENTIST: Task = {
  id: "a",
  title: "Dentista",
  date: "2030-01-15",
  whole_week: false,
  time: "10:00",
  duration_minutes: 30,
  status: "pending",
};
const MILK: Task = {
  ...DENTIST,
  title: "Leche",
  date: "2030-01-14",
  whole_week: true,
  time: null,
};

function changes(task: Task, values: Partial<FormValues>) {
  const after = toTask({ ...valuesOf(task), ...values });
  if (typeof after === "string") throw new Error(after);
  return changesOf(task, after);
}

test("a new task suggests the day on screen, but not one that has passed", () => {
  expect(emptyValues("2030-01-18", "2030-01-15").date).toBe("2030-01-18");
  expect(emptyValues("2030-01-14", "2030-01-15").date).toBe("2030-01-15");
});

test.each<[string, Task, Partial<FormValues>, object | null]>([
  ["nothing", DENTIST, {}, null],
  ["spaces", DENTIST, { title: " Dentista " }, null],
  ["the title", DENTIST, { title: "Médico" }, { title: "Médico" }],
  ["the time", DENTIST, { time: "12:00" }, { time: "12:00" }],
  ["no time", DENTIST, { time: "" }, { time: null }],
  ["no duration", DENTIST, { duration: " " }, { duration_minutes: null }],
  [
    "the day",
    DENTIST,
    { date: "2030-01-18" },
    { date: "2030-01-18", whole_week: false },
  ],
  [
    "a week, which has no time",
    DENTIST,
    { wholeWeek: true },
    { date: "2030-01-14", whole_week: true, time: null },
  ],
  ["another day of the same week", MILK, { date: "2030-01-20" }, null],
  ["the title of a week", MILK, { title: "Pan" }, { title: "Pan" }],
  [
    "from the week to a day",
    MILK,
    { wholeWeek: false, date: "2030-01-16", time: "09:00" },
    { date: "2030-01-16", whole_week: false, time: "09:00" },
  ],
])("changing %s sends only what is different", (_, task, values, expected) => {
  expect(changes(task, values)).toEqual(expected);
});

test("what the API could not read is explained before sending it", () => {
  const values = valuesOf(DENTIST);
  expect(toTask({ ...values, date: "" })).toBe("missing_day");
  for (const duration of ["una hora", "1.5", "-5", "1e3"]) {
    expect(toTask({ ...values, duration })).toBe("invalid_duration");
  }
});

test("days are calculated without the time zone or the changes of hour", () => {
  expect(addDays("2030-12-31", 1)).toBe("2031-01-01");
  expect(addDays("2030-03-31", 1)).toBe("2030-04-01");
  expect(addDays("2030-10-28", -1)).toBe("2030-10-27");
  expect(["2030-01-14", "2030-01-20"].map(mondayOf)).toEqual([
    "2030-01-14",
    "2030-01-14",
  ]);
  expect(mondayOf("2030-01-21")).toBe("2030-01-21");
});

test("days and weeks are written in Spanish", () => {
  const today = "2026-12-31";
  expect(nameOfDay("2026-12-31", today, texts)).toBe("Hoy");
  expect(nameOfDay("2027-01-01", today, texts)).toBe("Mañana");
  expect(nameOfDay("2026-12-30", today, texts)).toBe("Ayer");
  expect(nameOfDay("2027-01-02", today, texts)).toBe("sábado");
  expect(describeDay("2026-12-31", today, texts)).toBe("jueves, 31 de diciembre");
  expect(describeDay("2027-01-01", today, texts)).toBe("viernes, 1 de enero de 2027");
  expect(describeWeek("2026-12-31", texts)).toBe(
    "Semana del 28 de diciembre al 3 de enero",
  );
  expect(describeWeek("2026-12-27", texts)).toBe("Semana del 21 al 27 de diciembre");
});
