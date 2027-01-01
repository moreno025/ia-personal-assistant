import type { Language } from "@/lib/language";

const SIGN_OUT_DEADLINE_MS = 3000;

/** What a browser with notifications needs before the user presses the control. */
export type Push = {
  registration: ServiceWorkerRegistration;
  key: Uint8Array<ArrayBuffer>;
};

export type PushStatus =
  | { state: "unavailable" | "denied" | "failed" }
  | { state: "off" | "on"; push: Push };

/** Tell whether this device has notifications, and prepare it without asking. */
export async function readPush(): Promise<PushStatus> {
  if (!isAvailable()) return { state: "unavailable" };
  if (Notification.permission === "denied") return { state: "denied" };
  try {
    const [key, registration] = await Promise.all([
      readKey(),
      navigator.serviceWorker
        .register("/sw.js")
        .then(() => navigator.serviceWorker.ready),
    ]);
    const push = { registration, key };
    const subscription = await registration.pushManager.getSubscription();
    return { state: isCurrent(subscription, key) ? "on" : "off", push };
  } catch {
    return { state: "failed" };
  }
}

/** It must be called while the user presses: the iPhone rejects it later. */
export async function turnOn(
  { registration, key }: Push,
  language: Language,
): Promise<"on" | "off" | "denied" | "failed"> {
  const permission = await Notification.requestPermission();
  if (permission === "denied") return "denied";
  if (permission !== "granted") return "off";
  try {
    const previous = await registration.pushManager.getSubscription();
    // The browser does not accept a second key while there is a subscription.
    if (!isCurrent(previous, key)) await previous?.unsubscribe();
    const subscription = await registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: key,
    });
    if (await register(subscription, language)) return "on";
    await subscription.unsubscribe();
  } catch {
    // The browser did not accept the subscription.
  }
  return "failed";
}

/** Return whether it was turned off. If the API fails, nothing changes. */
export async function turnOff({ registration }: Push): Promise<boolean> {
  try {
    const subscription = await registration.pushManager.getSubscription();
    if (!subscription) return true;
    const { ok } = await post("unsubscribe", { endpoint: subscription.endpoint });
    return ok && (await subscription.unsubscribe());
  } catch {
    return false;
  }
}

/** Send a test to this device. A forgotten one is also removed from the browser. */
export async function sendTest({
  registration,
}: Push): Promise<"sent" | "forgotten" | "failed"> {
  try {
    const subscription = await registration.pushManager.getSubscription();
    if (!subscription) return "forgotten";
    const response = await post("test", { endpoint: subscription.endpoint });
    if (response.ok) return "sent";
    if (response.status !== 404) return "failed";
    await subscription.unsubscribe();
    return "forgotten";
  } catch {
    return "failed";
  }
}

/** Update this device if it has notifications. It asks nothing and never fails. */
export async function registerAgain(language: Language): Promise<void> {
  if (!isAvailable() || Notification.permission !== "granted") return;
  try {
    const registration = await navigator.serviceWorker.getRegistration();
    const subscription = await registration?.pushManager.getSubscription();
    if (subscription && isCurrent(subscription, await readKey())) {
      await register(subscription, language);
    }
  } catch {
    // The app works as usual, and the next time that it opens tries again.
  }
}

/** Turn them off when signing out. It never fails, even if the API does not answer. */
export async function forgetDevice(): Promise<void> {
  if (!isAvailable()) return;
  const deadline = new AbortController();
  const timer = setTimeout(() => deadline.abort(), SIGN_OUT_DEADLINE_MS);
  try {
    const registration = await navigator.serviceWorker.getRegistration();
    const subscription = await registration?.pushManager.getSubscription();
    if (!subscription) return;
    try {
      const { endpoint } = subscription;
      await post("unsubscribe", { endpoint }, deadline.signal);
    } finally {
      await subscription.unsubscribe();
    }
  } catch {
    // The push service will tell the API that this device no longer exists.
  } finally {
    clearTimeout(timer);
  }
}

/** Call `show` when a notification is pressed with the app open. */
export function onNotificationPressed(show: () => void): () => void {
  if (!("serviceWorker" in navigator)) return () => {};
  const worker = navigator.serviceWorker;
  const listen = ({ data }: MessageEvent<{ type?: unknown } | null>) => {
    if (data?.type === "notification-pressed") show();
  };
  worker.addEventListener("message", listen);
  return () => worker.removeEventListener("message", listen);
}

function isAvailable(): boolean {
  return (
    "serviceWorker" in navigator &&
    "PushManager" in globalThis &&
    "Notification" in globalThis
  );
}

/** Tell whether the API can send to a subscription, which belongs to one key. */
function isCurrent(
  subscription: PushSubscription | null,
  key: Uint8Array,
): boolean {
  const own = subscription?.options.applicationServerKey;
  if (!own) return false;
  const bytes = new Uint8Array(own);
  return bytes.length === key.length && bytes.every((byte, i) => byte === key[i]);
}

async function readKey(): Promise<Uint8Array<ArrayBuffer>> {
  const response = await fetch("/api/push/key", { cache: "no-store" });
  if (!response.ok) throw new Error("The key is not available");
  const { public_key } = (await response.json()) as { public_key: string };
  const base64 = public_key.replaceAll("-", "+").replaceAll("_", "/");
  return Uint8Array.from(atob(base64), (char) => char.charCodeAt(0));
}

/** Return whether the API knows the device. Without a connection it does not. */
async function register(
  subscription: PushSubscription,
  language: Language,
): Promise<boolean> {
  const { endpoint, keys } = subscription.toJSON();
  try {
    const { ok } = await post("subscribe", {
      endpoint,
      keys: { p256dh: keys?.p256dh, auth: keys?.auth },
      language,
    });
    return ok;
  } catch {
    return false;
  }
}

function post(
  action: string,
  body: object,
  signal?: AbortSignal,
): Promise<Response> {
  return fetch(`/api/push/${action}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
}
