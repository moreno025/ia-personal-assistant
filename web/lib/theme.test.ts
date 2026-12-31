// @vitest-environment jsdom
import { readFileSync } from "node:fs";

import { expect, test } from "vitest";

import { applyTheme, readTheme, THEME_COLORS, THEMES } from "./theme";

const css = readFileSync("app/globals.css", "utf8");

function colorsOf(theme: string): Map<string, string> {
  const block = css.split(`[data-theme="${theme}"] {`)[1]?.split("}")[0] ?? "";
  return new Map(
    [...block.matchAll(/--([\w-]+): (#[0-9a-f]{6});/g)].map(([, name, color]) => [
      name,
      color,
    ]),
  );
}

function luminance(color: string): number {
  const [red, green, blue] = [1, 3, 5].map((start) => {
    const channel = parseInt(color.slice(start, start + 2), 16) / 255;
    return channel <= 0.04045
      ? channel / 12.92
      : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

function contrast(one: string, other: string): number {
  const [light, dark] = [luminance(one), luminance(other)].sort((a, b) => b - a);
  return (light + 0.05) / (dark + 0.05);
}

const TEXT_PAIRS = [
  ["ink", "bg"],
  ["ink", "card"],
  ["ink", "soft"],
  ["ink", "sky-top"],
  ["ink", "sky-bottom"],
  ["muted", "card"],
  ["accent", "card"],
  ["on-main", "main"],
  ["on-accent", "accent"],
  ["on-bubble", "bubble"],
];

test("the contrast is calculated as WCAG defines it", () => {
  expect(contrast("#ffffff", "#000000")).toBeCloseTo(21);
  expect(contrast("#777777", "#ffffff")).toBeCloseTo(4.48, 2);
});

test("every theme defines the same variables", () => {
  const [first, ...others] = THEMES.map((theme) => [...colorsOf(theme).keys()]);
  expect(first).not.toEqual([]);
  for (const names of others) expect(names).toEqual(first);
});

test.each(
  THEMES.flatMap((theme) => TEXT_PAIRS.map(([text, back]) => [theme, text, back])),
)("%s: %s can be read on %s", (theme, text, back) => {
  const colors = colorsOf(theme);
  expect(
    contrast(colors.get(text) ?? "", colors.get(back) ?? ""),
  ).toBeGreaterThanOrEqual(4.5);
});

test.each([
  ["snow", "snow"],
  ["pond", "pond"],
  [undefined, "pond"],
  ['"><script>', "pond"],
])("the cookie %s means the theme %s", (value, theme) => {
  expect(readTheme(value)).toBe(theme);
});

test.each(THEMES)("the color around the app is the top of the sky of %s", (theme) => {
  expect(colorsOf(theme).get("sky-top")).toBe(THEME_COLORS[theme]);
});

test("choosing a theme changes the page and is remembered", () => {
  document.head.innerHTML = '<meta name="theme-color" content="#f6ecc6">';
  applyTheme("snow");
  expect(document.documentElement.dataset.theme).toBe("snow");
  expect(document.cookie).toContain("theme=snow");
  expect(document.querySelector("meta")?.content).toBe(THEME_COLORS.snow);
});
