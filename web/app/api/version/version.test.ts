import { afterEach, expect, test, vi } from "vitest";

import { GET } from "./route";

afterEach(() => vi.unstubAllEnvs());

test.each([
  ["dpl_example", "dpl_example"],
  [undefined, "local"],
])("the version %s is answered without a session", async (id, version) => {
  vi.stubEnv("VERCEL_DEPLOYMENT_ID", id);
  const response = GET();
  expect(await response.json()).toEqual({ version });
  expect(response.headers.get("cache-control")).toBe("no-store");
});
