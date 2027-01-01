const APP_NAME = "Asistente";

self.addEventListener("push", (event) => {
  const { title, body } = readContent(event.data);
  event.waitUntil(
    self.registration.showNotification(title, {
      body,
      icon: "/icons/icon-192.png",
    }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(showApp());
});

// Something is always shown: Safari revokes the permission after an invisible push.
function readContent(data) {
  try {
    const { title, body } = data.json();
    if (typeof title === "string" && typeof body === "string" && title) {
      return { title, body };
    }
  } catch {}
  return { title: APP_NAME, body: "" };
}

async function showApp() {
  const [open] = await self.clients.matchAll({
    type: "window",
    includeUncontrolled: true,
  });
  if (!open) {
    await self.clients.openWindow("/");
    return;
  }
  open.postMessage({ type: "notification-pressed" });
  await open.focus();
}
