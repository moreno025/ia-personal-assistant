import { afterEach, expect, test, vi } from "vitest";

import { changeSettings, loadSettings } from "./client";
import { fakeSettings } from "./fake-settings";
import {
  EMPTY_SETTINGS,
  reduceSettings,
  type SettingsEvent,
  type SettingsState,
} from "./settings";

afterEach(() => vi.unstubAllGlobals());

/** Apply every event, as React does, and remember each state. */
function store() {
  const states: SettingsState[] = [EMPTY_SETTINGS];
  return {
    states,
    last: () => states.at(-1)!,
    dispatch: (event: SettingsEvent) => {
      states.push(reduceSettings(states.at(-1)!, event));
    },
  };
}

const noConnection = () => {
  throw new TypeError("Failed to fetch");
};
const status = (code: number) => () => new Response(null, { status: code });

test("the settings are loaded", async () => {
  const server = fakeSettings({ language: "en" });
  const { last, dispatch } = store();
  await loadSettings(dispatch);
  expect(last()).toEqual({
    load: "ready",
    settings: server.settings,
    saving: false,
    notSaved: false,
  });
});

test.each([status(503), () => new Response("not json"), noConnection])(
  "settings that do not arrive are a failed load",
  async (answer) => {
    fakeSettings().next = [answer];
    const { last, dispatch } = store();
    await loadSettings(dispatch);
    expect(last().load).toBe("failed");
  },
);

test("a change shows its value only when it is saved", async () => {
  const server = fakeSettings();
  const { states, last, dispatch } = store();
  await loadSettings(dispatch);
  await changeSettings({ casualness: "formal" }, dispatch);

  expect(server.changes).toEqual([{ casualness: "formal" }]);
  expect(states.at(-2)).toMatchObject({
    saving: true,
    settings: { casualness: "buddy" },
  });
  expect(last()).toMatchObject({
    saving: false,
    settings: { casualness: "formal" },
  });
});

test.each([status(422), status(503), noConnection])(
  "a change that is not saved leaves the previous values and says so",
  async (answer) => {
    const server = fakeSettings();
    const { last, dispatch } = store();
    await loadSettings(dispatch);
    server.next = [answer];
    await changeSettings({ casualness: "formal" }, dispatch);
    expect(last()).toEqual({
      load: "ready",
      settings: server.settings,
      saving: false,
      notSaved: true,
    });

    await changeSettings({ casualness: "formal" }, dispatch);
    expect(last()).toMatchObject({
      notSaved: false,
      settings: { casualness: "formal" },
    });
  },
);

test.each([401, 403])("a %i is an expired session", async (code) => {
  const server = fakeSettings();
  const { last, dispatch } = store();
  server.next = [status(code)];
  await loadSettings(dispatch);
  expect(last().load).toBe("expired");

  await loadSettings(dispatch);
  server.next = [status(code)];
  await changeSettings({ practice: true }, dispatch);
  expect(last().load).toBe("expired");
});
