import { afterEach, expect, test, vi } from "vitest";

import { fakeBrowser, KEY, OTHER_KEY, removeFakeBrowser } from "./fake-browser";
import {
  forgetDevice,
  onNotificationPressed,
  type Push,
  readPush,
  registerAgain,
  sendTest,
  turnOff,
  turnOn,
} from "./push";

afterEach(() => {
  vi.useRealTimers();
  removeFakeBrowser();
});

async function prepare(): Promise<Push> {
  const status = await readPush();
  if (!("push" in status)) throw new Error(`It is ${status.state}`);
  return status.push;
}

const stateOf = async () => (await readPush()).state;

test("a browser without notifications is told apart", async () => {
  expect(await stateOf()).toBe("unavailable");
});

test.each([
  ["denied", { permission: "denied" }],
  ["off", {}],
  ["on", { permission: "granted", subscribedWith: KEY }],
  ["off", { permission: "granted", subscribedWith: OTHER_KEY }],
] as const)("the state is %s with %o", async (state, options) => {
  const browser = fakeBrowser(options);
  expect(await stateOf()).toBe(state);
  expect(browser.steps).not.toContain("permission");
});

test.each([503, null])("without the key of the API (%s) it is not known", async (status) => {
  const browser = fakeBrowser();
  browser.failures.key = status;
  expect(await stateOf()).toBe("failed");
});

test("turning it on asks first and registers the device", async () => {
  const browser = fakeBrowser();
  const push = await prepare();
  browser.steps = [];

  expect(await turnOn(push, "en")).toBe("on");

  expect(browser.steps).toEqual([
    "permission",
    "browser subscribe",
    "api subscribe",
  ]);
  expect(browser.devices).toEqual([
    {
      endpoint: "https://web.push.apple.com/1",
      keys: { p256dh: "p256dh", auth: "auth" },
      language: "en",
    },
  ]);
  expect(await stateOf()).toBe("on");
});

test.each([
  ["denied", "denied"],
  ["default", "off"],
] as const)("a permission that ends as %s leaves it %s", async (answer, result) => {
  const browser = fakeBrowser({ answer });
  expect(await turnOn(await prepare(), "es")).toBe(result);
  expect(browser.isSubscribed()).toBe(false);
  expect(browser.devices).toEqual([]);
});

test.each([422, 503, null])("if the API fails with %s, the browser is not subscribed", async (status) => {
  const browser = fakeBrowser();
  const push = await prepare();
  browser.failures.subscribe = status;

  expect(await turnOn(push, "es")).toBe("failed");

  expect(await stateOf()).toBe("off");
});

test("a subscription with another key is replaced", async () => {
  const browser = fakeBrowser({
    permission: "granted",
    subscribedWith: OTHER_KEY,
  });
  expect(await turnOn(await prepare(), "es")).toBe("on");
  expect(browser.devices.map(({ endpoint }) => endpoint)).toEqual([
    "https://web.push.apple.com/2",
  ]);
});

test("turning it off removes it from the API and from the browser", async () => {
  const browser = fakeBrowser();
  const push = await prepare();
  await turnOn(push, "es");

  expect(await turnOff(push)).toBe(true);

  expect(browser.devices).toEqual([]);
  expect(await stateOf()).toBe("off");
  expect(await turnOff(push)).toBe(true);
});

test.each([503, null])("it stays on if the API fails with %s", async (status) => {
  const browser = fakeBrowser();
  const push = await prepare();
  await turnOn(push, "es");
  browser.failures.unsubscribe = status;

  expect(await turnOff(push)).toBe(false);

  expect(await stateOf()).toBe("on");
});

test.each([
  [undefined, "sent", "on"],
  [404, "forgotten", "off"],
  [503, "failed", "on"],
  [null, "failed", "on"],
] as const)("a test that the API answers with %s is %s", async (status, result, state) => {
  const browser = fakeBrowser();
  const push = await prepare();
  await turnOn(push, "es");
  if (status !== undefined) browser.failures.test = status;

  expect(await sendTest(push)).toBe(result);

  expect(await stateOf()).toBe(state);
});

test("a known device is registered again without asking anything", async () => {
  const browser = fakeBrowser({ permission: "granted", subscribedWith: KEY });
  await registerAgain("en");
  expect(browser.devices).toMatchObject([{ language: "en" }]);
  expect(browser.steps).toEqual(["api key", "api subscribe"]);
});

test.each([
  ["that never had them", {}],
  ["that denied them", { permission: "denied" }],
  ["that turned them off", { permission: "granted" }],
  ["of another key", { permission: "granted", subscribedWith: OTHER_KEY }],
] as const)("a device %s is not registered again", async (_, options) => {
  const browser = fakeBrowser(options);
  await registerAgain("es");
  expect(browser.devices).toEqual([]);
  expect(browser.steps).not.toContain("permission");
});

test("registering again never fails", async () => {
  await registerAgain("es");
  const browser = fakeBrowser({ permission: "granted", subscribedWith: KEY });
  for (const action of ["subscribe", "key"]) {
    browser.failures[action] = null;
    await registerAgain("es");
  }
  expect(browser.isSubscribed()).toBe(true);
});

test("signing out removes the device from the API and from the browser", async () => {
  const browser = fakeBrowser();
  await turnOn(await prepare(), "es");
  await forgetDevice();
  expect(browser.devices).toEqual([]);
  expect(browser.isSubscribed()).toBe(false);
});

test.each([401, 503, null])("signing out removes it from the browser if the API fails with %s", async (status) => {
  const browser = fakeBrowser({ permission: "granted", subscribedWith: KEY });
  browser.failures.unsubscribe = status;
  await forgetDevice();
  expect(browser.isSubscribed()).toBe(false);
});

test("signing out waits three seconds for the API at most", async () => {
  const browser = fakeBrowser({ permission: "granted", subscribedWith: KEY });
  browser.failures.unsubscribe = "never";
  vi.useFakeTimers();
  const pending = forgetDevice();

  await vi.advanceTimersByTimeAsync(2999);
  expect(browser.isSubscribed()).toBe(true);
  await vi.advanceTimersByTimeAsync(1);
  await pending;
  expect(browser.isSubscribed()).toBe(false);
});

test("signing out does nothing without notifications", async () => {
  await forgetDevice();
  const browser = fakeBrowser();
  await forgetDevice();
  expect(browser.steps).toEqual([]);
});

test("only a pressed notification is heard, until it stops listening", () => {
  const browser = fakeBrowser();
  const show = vi.fn();
  const stop = onNotificationPressed(show);

  browser.press(null);
  browser.press({ type: "other" });
  expect(show).not.toHaveBeenCalled();
  browser.press();
  stop();
  browser.press();
  expect(show).toHaveBeenCalledOnce();
});
