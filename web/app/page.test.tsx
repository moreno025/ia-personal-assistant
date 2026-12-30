import { renderToStaticMarkup } from "react-dom/server";
import { expect, test, vi } from "vitest";

import { texts } from "@/lib/texts";

import HomePage from "./page";

vi.mock("next/headers", () => ({
  cookies: async () => new Map([["theme", { value: "snow" }]]),
}));
vi.mock("@/app/login/actions", () => ({ signOut: vi.fn() }));

test("the server sends the page with the landscape and the remembered theme", async () => {
  const page = renderToStaticMarkup(await HomePage());
  expect(page).toContain(`aria-label="${texts.landscape}"`);
  expect(page).toContain(
    `aria-label="${texts.theme.names.snow}" aria-pressed="true"`,
  );
});
