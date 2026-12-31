import { renderToStaticMarkup } from "react-dom/server";
import { expect, test, vi } from "vitest";

import { textsFor } from "@/lib/texts";

import Login from "./page";

const texts = textsFor("es");

vi.mock("next/headers", () => ({ cookies: async () => new Map() }));

test("the login has a label for each field and no error at first", async () => {
  const page = renderToStaticMarkup(await Login());
  expect(page).toContain(`<label for="email">${texts.login.email}</label>`);
  expect(page).toContain(`<label for="password">${texts.login.password}</label>`);
  expect(page).toContain('<p role="alert"></p>');
});
