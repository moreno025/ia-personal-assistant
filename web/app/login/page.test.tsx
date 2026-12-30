import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";

import { texts } from "@/lib/texts";

import Login from "./page";

test("the login has a label for each field and no error at first", () => {
  const page = renderToStaticMarkup(<Login />);
  expect(page).toContain(`<label for="email">${texts.login.email}</label>`);
  expect(page).toContain(`<label for="password">${texts.login.password}</label>`);
  expect(page).toContain('<p role="alert"></p>');
});
