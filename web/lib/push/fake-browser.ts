import { vi } from "vitest";

type Options = {
  permission?: NotificationPermission;
  /** What the user answers when the permission is requested. */
  answer?: NotificationPermission;
  /** The key of a subscription that the browser already has. */
  subscribedWith?: string;
};

type Device = { endpoint: string; keys: object; language: string };

export const KEY = "BAEC";
export const OTHER_KEY = "BAMD";

const bytesOf = (key: string) =>
  Uint8Array.from(atob(key), (char) => char.charCodeAt(0));

/** Simulate a browser with notifications and `/api/push`. */
export function fakeBrowser({
  permission = "default",
  answer = "granted",
  subscribedWith,
}: Options = {}) {
  const others = globalThis.fetch;
  let created = 0;
  let subscription: ReturnType<typeof subscribe> | null = null;

  const browser = {
    /** What was requested to the browser and to the API, in order. */
    steps: [] as string[],
    /** The devices that the API knows. */
    devices: [] as Device[],
    /** Status with which an endpoint of the API fails, or null without connection. */
    failures: {} as Record<string, number | null | "never">,
    isSubscribed: () => subscription !== null,
    /** Press a notification while the app is open. */
    press: (data: unknown = { type: "notification-pressed" }) =>
      worker.dispatchEvent(new MessageEvent("message", { data })),
  };

  function subscribe(key: Uint8Array) {
    const endpoint = `https://web.push.apple.com/${++created}`;
    return {
      endpoint,
      options: { applicationServerKey: key.slice().buffer },
      toJSON: () => ({
        endpoint,
        expirationTime: null,
        keys: { p256dh: "p256dh", auth: "auth" },
      }),
      unsubscribe: async () => {
        browser.steps.push("browser unsubscribe");
        subscription = null;
        return true;
      },
    };
  }
  if (subscribedWith) subscription = subscribe(bytesOf(subscribedWith));

  const registration = {
    pushManager: {
      getSubscription: async () => subscription,
      subscribe: async (options: PushSubscriptionOptionsInit) => {
        browser.steps.push("browser subscribe");
        if (subscription) throw new DOMException("", "InvalidStateError");
        subscription = subscribe(options.applicationServerKey as Uint8Array);
        return subscription;
      },
    },
  };
  const worker = Object.assign(new EventTarget(), {
    register: async () => registration,
    ready: Promise.resolve(registration),
    getRegistration: async () => registration,
  });
  Object.defineProperty(navigator, "serviceWorker", {
    configurable: true,
    value: worker,
  });
  vi.stubGlobal("PushManager", class {});
  const notification = {
    permission,
    requestPermission: async () => {
      browser.steps.push("permission");
      notification.permission = answer;
      return answer;
    },
  };
  vi.stubGlobal("Notification", notification);

  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (!path.startsWith("/api/push/")) return others(path, init);
    const action = path.replace("/api/push/", "");
    browser.steps.push(`api ${action}`);
    if (action in browser.failures) {
      const status = browser.failures[action];
      if (status === "never") {
        return new Promise((_, reject) => {
          init?.signal?.addEventListener("abort", () =>
            reject(new DOMException("", "AbortError")),
          );
        });
      }
      if (status === null) throw new TypeError("Failed to fetch");
      return new Response(null, { status });
    }
    if (action === "key") return Response.json({ public_key: KEY });
    const device = JSON.parse(String(init?.body)) as Device;
    if (action !== "test") {
      browser.devices = browser.devices.filter(
        ({ endpoint }) => endpoint !== device.endpoint,
      );
    }
    if (action === "subscribe") browser.devices.push(device);
    return new Response(null, { status: 204 });
  });
  return browser;
}

export function removeFakeBrowser() {
  Reflect.deleteProperty(navigator, "serviceWorker");
  vi.unstubAllGlobals();
}
