import { existsSync } from "node:fs";

import { beforeEach, expect, test, vi } from "vitest";

import { GET } from "./route";

const cookies = new Map<string, { value: string }>();

vi.mock("next/headers", () => ({ cookies: async () => cookies }));

beforeEach(() => cookies.clear());

test.each([
  ["es", "Asistente"],
  ["en", "Assistant"],
])("in %s the app is called %s", async (language, name) => {
  cookies.set("language", { value: language });
  const response = await GET();
  expect(response.headers.get("content-type")).toBe("application/manifest+json");
  expect(await response.json()).toMatchObject({
    name,
    short_name: name,
    lang: language,
    start_url: "/",
    display: "standalone",
  });
});

test("the colors are those of the theme, and every icon exists", async () => {
  cookies.set("theme", { value: "snow" });
  const { theme_color, icons } = await (await GET()).json();
  expect(theme_color).toBe("#16243f");
  expect(icons).toHaveLength(3);
  for (const { src } of icons) expect(existsSync(`public${src}`)).toBe(true);
});
