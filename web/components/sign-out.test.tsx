// @vitest-environment jsdom
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { signOut } from "@/app/login/actions";
import { fakeBrowser, KEY, removeFakeBrowser } from "@/lib/push/fake-browser";
import { textsFor } from "@/lib/texts";

import { SignOut } from "./sign-out";

vi.mock("@/app/login/actions", () => ({ signOut: vi.fn() }));

const pressSignOut = () =>
  userEvent.click(screen.getByRole("button", { name: textsFor("es").signOut }));

beforeEach(() => {
  vi.mocked(signOut).mockReset();
});

afterEach(() => {
  cleanup();
  removeFakeBrowser();
});

test("the notifications are turned off before closing the session", async () => {
  const browser = fakeBrowser({ permission: "granted", subscribedWith: KEY });
  vi.mocked(signOut).mockImplementation(async () => {
    browser.steps.push("sign out");
  });
  render(<SignOut />);

  await pressSignOut();

  await waitFor(() =>
    expect(browser.steps).toEqual([
      "api unsubscribe",
      "browser unsubscribe",
      "sign out",
    ]),
  );
});

test("the session is closed without the API and without notifications", async () => {
  const browser = fakeBrowser({ permission: "granted", subscribedWith: KEY });
  browser.failures.unsubscribe = null;
  render(<SignOut />);
  await pressSignOut();
  await waitFor(() => expect(signOut).toHaveBeenCalledOnce());
  expect(browser.isSubscribed()).toBe(false);

  removeFakeBrowser();
  await pressSignOut();
  await waitFor(() => expect(signOut).toHaveBeenCalledTimes(2));
});
