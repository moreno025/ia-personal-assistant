import type { Metadata, Viewport } from "next";
import { Figtree, Shippori_Mincho } from "next/font/google";

import { TextsProvider } from "@/components/texts";
import { currentLanguage } from "@/lib/server/language";
import { currentTheme } from "@/lib/server/theme";
import { textsFor } from "@/lib/texts";
import { THEME_COLORS } from "@/lib/theme";

import "./globals.css";

const titleFont = Shippori_Mincho({
  weight: "600",
  subsets: ["latin"],
  variable: "--font-title",
});
const textFont = Figtree({ subsets: ["latin"], variable: "--font-text" });

export async function generateMetadata(): Promise<Metadata> {
  const title = textsFor(await currentLanguage()).appName;
  return {
    title,
    appleWebApp: { title, statusBarStyle: "default" },
    icons: { icon: "/icons/icon.svg", apple: "/icons/icon-180.png" },
  };
}

export async function generateViewport(): Promise<Viewport> {
  return {
    viewportFit: "cover",
    themeColor: THEME_COLORS[await currentTheme()],
    // The keyboard of the phone makes the page shorter instead of covering the field.
    interactiveWidget: "resizes-content",
  };
}

export default async function RootLayout({ children }: LayoutProps<"/">) {
  const language = await currentLanguage();

  return (
    <html
      lang={language}
      data-theme={await currentTheme()}
      className={`${titleFont.variable} ${textFont.variable}`}
    >
      <head>
        {/* The cookies choose the name of the app, and Next.js would not send them. */}
        <link
          rel="manifest"
          href="/manifest.webmanifest"
          crossOrigin="use-credentials"
        />
      </head>
      <body>
        <TextsProvider language={language}>{children}</TextsProvider>
      </body>
    </html>
  );
}
