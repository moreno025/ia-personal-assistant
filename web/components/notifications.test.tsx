// @vitest-environment jsdom
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { fakeDialogs } from "@/lib/agenda/fake-tasks";
import { fakeBrowser, KEY, removeFakeBrowser } from "@/lib/push/fake-browser";
import { fakeSettings } from "@/lib/settings/fake-settings";
import { textsFor } from "@/lib/texts";

import { Settings } from "./settings";
import { TextsProvider } from "./texts";

vi.mock("next/navigation", () => ({ useRouter: () => ({ refresh: vi.fn() }) }));
vi.mock("@/app/login/actions", () => ({ signOut: vi.fn() }));

const texts = textsFor("es").settings;
const own = texts.notifications;
const user = userEvent.setup();
const ON = { permission: "granted", subscribedWith: KEY } as const;

const press = (name: string) => user.click(screen.getByRole("button", { name }));
const group = (name = own.title) => within(screen.getByRole("group", { name }));
const box = () => group().queryByRole<HTMLInputElement>("checkbox");
const testButton = () => screen.queryByRole("button", { name: own.test });

beforeEach(fakeDialogs);

afterEach(() => {
  cleanup();
  removeFakeBrowser();
});

async function open() {
  fakeSettings();
  render(<Settings theme="pond" />);
  await press(texts.title);
  await waitFor(() => expect(screen.queryByText(own.loading)).toBeNull());
}

test("they are turned on, and are still on when the panel opens again", async () => {
  const browser = fakeBrowser();
  await open();
  expect(box()?.checked).toBe(false);
  expect(testButton()).toBeNull();
  expect(browser.steps).not.toContain("permission");

  await user.click(box()!);
  await waitFor(() => expect(box()?.checked).toBe(true));
  expect(browser.devices).toMatchObject([{ language: "es" }]);

  await press(texts.close);
  await press(texts.title);
  await waitFor(() => expect(box()?.checked).toBe(true));
  expect(testButton()).not.toBeNull();
});

test("they are turned off", async () => {
  const browser = fakeBrowser(ON);
  await open();
  await user.click(box()!);
  await waitFor(() => expect(box()?.checked).toBe(false));
  expect(browser.isSubscribed()).toBe(false);
  expect(testButton()).toBeNull();
});

test("a browser without them, like the iPhone without installing, says what to do", async () => {
  await open();
  expect(screen.getByText(own.unavailable).textContent).toContain(
    "pantalla de inicio",
  );
  expect(box()).toBeNull();
});

test("a denied permission says where to change it", async () => {
  fakeBrowser({ permission: "denied" });
  await open();
  expect(screen.getByText(own.denied)).toBeDefined();
  expect(box()).toBeNull();
});

test("denying it when asked says the same", async () => {
  fakeBrowser({ answer: "denied" });
  await open();
  await user.click(box()!);
  expect(await screen.findByText(own.denied)).toBeDefined();
  expect(box()).toBeNull();
});

test("closing the request without an answer changes nothing", async () => {
  fakeBrowser({ answer: "default" });
  await open();
  await user.click(box()!);
  await waitFor(() =>
    expect(box()?.getAttribute("aria-disabled")).toBe("false"),
  );
  expect(box()?.checked).toBe(false);
  expect(group().getByRole("alert").textContent).toBe("");
});

test.each([
  ["off", {}, "subscribe", own.problems.notTurnedOn, false],
  ["on", ON, "unsubscribe", own.problems.notTurnedOff, true],
] as const)("if the API fails, they stay %s and it says so", async (_, options, action, text, checked) => {
  const browser = fakeBrowser(options);
  browser.failures[action] = 503;
  await open();
  await user.click(box()!);
  expect(await screen.findByText(text)).toBeDefined();
  expect(box()?.checked).toBe(checked);
});

test("the test says that it was sent", async () => {
  const browser = fakeBrowser(ON);
  await open();
  await press(own.test);
  expect(await screen.findByText(own.sent)).toBeDefined();
  expect(browser.steps.at(-1)).toBe("api test");
});

test("a test that fails says so, and the next one forgets it", async () => {
  const browser = fakeBrowser(ON);
  browser.failures.test = 503;
  await open();
  await press(own.test);
  expect(await screen.findByText(own.problems.notSent)).toBeDefined();
  expect(box()?.checked).toBe(true);

  browser.failures = {};
  await press(own.test);
  expect(await screen.findByText(own.sent)).toBeDefined();
  expect(screen.queryByText(own.problems.notSent)).toBeNull();
});

test("a forgotten device is shown as off and can be turned on again", async () => {
  const browser = fakeBrowser(ON);
  browser.failures.test = 404;
  await open();
  await press(own.test);
  expect(await screen.findByText(own.problems.forgotten)).toBeDefined();
  expect(box()?.checked).toBe(false);

  await user.click(box()!);
  await waitFor(() => expect(box()?.checked).toBe(true));
  expect(screen.queryByText(own.problems.forgotten)).toBeNull();
});

test("without the API the state can be read again", async () => {
  const browser = fakeBrowser(ON);
  browser.failures.key = 503;
  await open();
  expect(screen.getByText(own.loadFailed)).toBeDefined();
  expect(box()).toBeNull();

  browser.failures = {};
  await press(own.loadAgain);
  await waitFor(() => expect(box()?.checked).toBe(true));
});

test("in English, the device is registered in English", async () => {
  const browser = fakeBrowser();
  const english = textsFor("en").settings;
  fakeSettings();
  render(
    <TextsProvider language="en">
      <Settings theme="pond" />
    </TextsProvider>,
  );
  await press(english.title);
  await user.click(
    await screen.findByRole("checkbox", { name: english.notifications.turnOn }),
  );
  await screen.findByRole("button", { name: english.notifications.test });
  expect(browser.devices).toMatchObject([{ language: "en" }]);
});
