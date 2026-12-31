import { renderToStaticMarkup } from "react-dom/server";
import { expect, test, vi } from "vitest";

import { textsFor } from "@/lib/texts";

import HomePage from "./page";

const texts = textsFor("es");

vi.mock("next/headers", () => ({
  cookies: async () => new Map(),
}));
vi.mock("next/navigation", () => ({ useRouter: () => ({}) }));
vi.mock("@/app/login/actions", () => ({ signOut: vi.fn() }));

test("the server sends the page with the landscape and the settings", async () => {
  const page = renderToStaticMarkup(await HomePage());
  expect(page).toContain(`aria-label="${texts.landscape}"`);
  expect(page).toContain(texts.settings.title);
});
