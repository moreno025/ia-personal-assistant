import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";

import { Reply, SpokenReply } from "./reply";

const show = (text: string) => renderToStaticMarkup(<Reply text={text} />);

test("lists and bold are shown", () => {
  const reply = show("Hoy:\n\n- **Pan**\n- Leche");
  expect(reply).toContain("<strong>Pan</strong>");
  expect(reply).toContain("<li>Leche</li>");
});

test("an image is not loaded and leaves its description", () => {
  const reply = show("![Un gato](https://example.com/cat.png?data=secret)");
  expect(reply).toBe("<p>Un gato</p>");
});

test.each([
  "<img src=x onerror=alert(1)>",
  "<script>alert(1)</script>",
  'Hola <iframe src="https://example.com"></iframe>',
])("HTML is not interpreted: %s", (text) => {
  expect(show(text)).not.toMatch(/<(img|script|iframe)/);
});

test.each([
  "[Pulsa](javascript:alert(1))",
  "[Pulsa](JaVaScRiPt:alert(1))",
  "[Pulsa](data:text/html,<script>alert(1)</script>)",
  "<javascript:alert(1)>",
])("a link cannot run code: %s", (text) => {
  expect(show(text)).not.toMatch(/href="(?!")/);
});

test("a link opens outside the app without telling where it comes from", () => {
  expect(show("[Web](https://example.com)")).toContain(
    '<a href="https://example.com" target="_blank" rel="noopener noreferrer">',
  );
});

test("the text for the screen reader has no formatting and keeps the words apart", () => {
  const spoken = renderToStaticMarkup(
    <SpokenReply text={"Hoy:\n\n- **Pan**\n- [Leche](https://example.com)"} />,
  );
  expect(spoken).not.toMatch(/[<*]/);
  expect(spoken.split(/\s+/).filter(Boolean)).toEqual(["Hoy:", "Pan", "Leche"]);
});
