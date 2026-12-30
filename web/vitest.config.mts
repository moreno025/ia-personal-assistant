import { fileURLToPath } from "node:url";

import { defineConfig } from "vitest/config";

export default defineConfig({
  resolve: {
    alias: {
      "@": fileURLToPath(new URL(".", import.meta.url)),
      // Next.js replaces this import; outside it, the package always fails.
      "server-only": fileURLToPath(
        new URL(
          "node_modules/next/dist/compiled/server-only/empty.js",
          import.meta.url,
        ),
      ),
    },
  },
  test: {
    env: {
      API_URL: "https://api.example.com",
      SUPABASE_URL: "https://project.example.com",
      SUPABASE_PUBLISHABLE_KEY: "sb_publishable_example",
    },
  },
});
