import { expect, test } from "vitest";

import { describeDay, describeWeek, nameOfDay } from "@/lib/agenda/dates";

import { textsFor } from ".";

const english = textsFor("en");

/** Every text, with the place that it has. The functions receive examples. */
function flatten(value: unknown, path = ""): [string, string][] {
  if (typeof value === "string") return [[path, value]];
  if (typeof value === "function") {
    return [[path, String((value as (...a: unknown[]) => unknown)("1", "2"))]];
  }
  return Object.entries(value as object).flatMap(([name, inside]) =>
    flatten(inside, `${path}.${name}`),
  );
}

test("no English text is empty or was left in Spanish", () => {
  const spanish = new Map(flatten(textsFor("es")));
  const same = flatten(english)
    .filter(([path, text]) => !text.trim() || spanish.get(path) === text)
    .map(([path]) => path);
  expect(same).toEqual([
    ".settings.memories.actionOn",
    ".settings.phrases.actionOn",
    ".settings.assistant.tones.formal",
    ".tabs.chat",
    ".agenda.duration",
    ".agenda.actionOn",
  ]);
});

test("the days are written in English", () => {
  const today = "2026-12-31";
  expect(nameOfDay(today, today, english)).toBe("Today");
  expect(nameOfDay("2027-01-02", today, english)).toBe("Saturday");
  expect(describeDay(today, today, english)).toBe("Thursday 31 December");
  expect(describeDay("2027-01-01", today, english)).toBe(
    "Friday, 1 January 2027",
  );
});

test("a week between two months is written in English", () => {
  expect(describeWeek("2026-12-31", english)).toBe(
    "Week from 28 December to 3 January",
  );
  expect(describeWeek("2026-12-27", english)).toBe(
    "Week from 21 to 27 December",
  );
});
