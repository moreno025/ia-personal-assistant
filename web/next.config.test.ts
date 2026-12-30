import { expect, test } from "vitest";

import nextConfig from "./next.config";

test("no page can be indexed or embedded", async () => {
  const [{ source, headers }] = await nextConfig.headers!();
  expect(source).toBe("/:path*");
  expect(headers).toEqual(
    expect.arrayContaining([
      { key: "X-Robots-Tag", value: "noindex, nofollow" },
      { key: "Content-Security-Policy", value: "frame-ancestors 'none'" },
    ]),
  );
});
