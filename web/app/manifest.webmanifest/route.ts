import type { MetadataRoute } from "next";

import { currentLanguage } from "@/lib/server/language";
import { currentTheme } from "@/lib/server/theme";
import { textsFor } from "@/lib/texts";
import { THEME_COLORS } from "@/lib/theme";

/** A route and not `app/manifest.ts`, because the name depends on a cookie. */
export async function GET(): Promise<Response> {
  const language = await currentLanguage();
  const name = textsFor(language).appName;
  const color = THEME_COLORS[await currentTheme()];
  const manifest: MetadataRoute.Manifest = {
    id: "/",
    name,
    short_name: name,
    lang: language,
    start_url: "/",
    scope: "/",
    display: "standalone",
    theme_color: color,
    background_color: color,
    icons: [
      { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png" },
      {
        src: "/icons/icon-maskable-512.png",
        sizes: "512x512",
        type: "image/png",
        purpose: "maskable",
      },
    ],
  };
  return Response.json(manifest, {
    headers: {
      "Content-Type": "application/manifest+json",
      "Cache-Control": "private, no-cache",
    },
  });
}
