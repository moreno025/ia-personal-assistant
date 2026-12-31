import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, expect, test, vi } from "vitest";

import RootLayout, { generateMetadata, generateViewport } from "./layout";
import Login from "./login/page";

const cookies = new Map<string, { value: string }>();

vi.mock("next/headers", () => ({ cookies: async () => cookies }));
vi.mock("next/font/google", () => ({
  Figtree: () => ({ variable: "text" }),
  Shippori_Mincho: () => ({ variable: "title" }),
}));

beforeEach(() => cookies.clear());

const draw = async () =>
  renderToStaticMarkup(
    await RootLayout({ children: await Login(), params: Promise.resolve({}) }),
  );

test("the server already draws the page in English and with its theme", async () => {
  cookies.set("language", { value: "en" }).set("theme", { value: "snow" });
  const page = await draw();
  expect(page).toContain('<html lang="en" data-theme="snow"');
  expect(page).toContain("<h1>Sign in</h1>");
  expect(page).toContain('<label for="password">Password</label>');
  expect(page).toContain(
    '<link rel="manifest" href="/manifest.webmanifest" crossorigin="use-credentials"/>',
  );
  expect(await generateMetadata()).toMatchObject({
    title: "Assistant",
    appleWebApp: { title: "Assistant" },
  });
  expect(await generateViewport()).toMatchObject({
    themeColor: "#16243f",
    viewportFit: "cover",
  });
});

test.each([undefined, "fr"])(
  "with the language %s the page is in Spanish",
  async (value) => {
    if (value) cookies.set("language", { value });
    const page = await draw();
    expect(page).toContain('<html lang="es" data-theme="pond"');
    expect(page).toContain("<h1>Iniciar sesión</h1>");
    expect(await generateMetadata()).toMatchObject({ title: "Asistente" });
  },
);
