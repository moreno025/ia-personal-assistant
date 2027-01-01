import { readFileSync } from "node:fs";

import { expect, test } from "vitest";

const vercel = JSON.parse(
  readFileSync(new URL("../vercel.json", import.meta.url), "utf8"),
);

test("every public address leads to the web app, never to the API", () => {
  expect(vercel.rewrites.length).toBeGreaterThan(0);
  for (const { destination } of vercel.rewrites) {
    expect(destination).toEqual({ service: "web" });
  }
  // Another way to make a service public, which the rewrites do not show.
  expect(vercel).not.toHaveProperty("routes");
});

test("only the web app reaches the API, with the variable that it reads", () => {
  expect(Object.keys(vercel.services)).toEqual(["web", "api"]);
  expect(vercel.services.web.bindings).toEqual([
    { type: "service", service: "api", format: "url", env: "API_URL" },
  ]);
  expect(vercel.services.api).not.toHaveProperty("bindings");
});

test("everything runs next to the database", () => {
  expect(vercel.regions).toEqual(["dub1"]);
  for (const service of Object.values(vercel.services)) {
    expect(JSON.stringify(service)).not.toContain('"regions"');
  }
});

test("only main is published", () => {
  expect(vercel.git.deploymentEnabled).toEqual({ "**": false, main: true });
});

test("the scheduled work is private: it runs a module, never a path", () => {
  const schedules = Object.values(vercel.schedules);
  expect(schedules.length).toBeGreaterThan(0);
  for (const schedule of schedules) {
    expect(schedule).toHaveProperty("entrypoint");
    expect(schedule).not.toHaveProperty("path");
  }
  // The previous way to schedule, which always calls a public path.
  expect(vercel).not.toHaveProperty("crons");
});
