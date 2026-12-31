import { afterEach, expect, test, vi } from "vitest";

import { askVersion, isNewVersion } from "./version";

afterEach(() => vi.unstubAllGlobals());

test.each([
  ["the same identifier", { version: "v1" }, false],
  ["another identifier", { version: "v2" }, true],
  ["a failure", null, false],
  ["an empty identifier", { version: "" }, false],
  ["another shape", { version: 2 }, false],
  ["a text", "v2", false],
])("%s decides the notice", (_, answer, expected) => {
  expect(isNewVersion("v1", answer)).toBe(expected);
});

test.each([
  ["a network failure", () => Promise.reject(new Error("offline"))],
  ["an error", async () => Response.json({ version: "v2" }, { status: 503 })],
  ["a page", async () => new Response("<html>")],
])("%s means that the version is not known", async (_, answer) => {
  vi.stubGlobal("fetch", answer);
  expect(await askVersion()).toBeNull();
});
