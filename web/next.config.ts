import type { NextConfig } from "next";

import { isInVercel, readApiUrl, readSupabaseConfig } from "./lib/server/config";

readSupabaseConfig();
if (!isInVercel()) readApiUrl();

const nextConfig: NextConfig = {
  agentRules: false,
  experimental: { agentUpgrade: false },
  headers: async () => [
    {
      source: "/:path*",
      headers: [
        { key: "X-Robots-Tag", value: "noindex, nofollow" },
        { key: "Content-Security-Policy", value: "frame-ancestors 'none'" },
        { key: "X-Frame-Options", value: "DENY" },
      ],
    },
  ],
};

export default nextConfig;
