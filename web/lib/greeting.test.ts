import { expect, test } from "vitest";

import { greetingAt } from "./greeting";

test.each([
  [0, "night"],
  [5, "night"],
  [6, "morning"],
  [11, "morning"],
  [12, "afternoon"],
  [17, "afternoon"],
  [19, "afternoon"],
  [20, "night"],
  [23, "night"],
] as const)("at %i it is %s", (hour, greeting) => {
  expect(greetingAt(hour)).toBe(greeting);
});
