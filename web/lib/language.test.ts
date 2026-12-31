// @vitest-environment jsdom
import { expect, test } from "vitest";

import { readLanguage, rememberLanguage } from "./language";

test.each([
  ["en", "en"],
  ["es", "es"],
  ["fr", "es"],
  [undefined, "es"],
  ['"><script>', "es"],
])("the cookie %s means the language %s", (value, language) => {
  expect(readLanguage(value)).toBe(language);
});

test("the chosen language is remembered", () => {
  rememberLanguage("en");
  expect(document.cookie).toContain("language=en");
});
