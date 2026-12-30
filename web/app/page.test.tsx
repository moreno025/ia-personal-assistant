import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";

import Home from "./page";

test("the page shows its title", () => {
  expect(renderToStaticMarkup(<Home />)).toContain("<h1>Asistente</h1>");
});
