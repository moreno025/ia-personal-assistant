import type { Metadata, Viewport } from "next";
import { Figtree, Shippori_Mincho } from "next/font/google";

import { currentTheme } from "@/lib/server/theme";
import { texts } from "@/lib/texts";

import "./globals.css";

const titleFont = Shippori_Mincho({
  weight: "600",
  subsets: ["latin"],
  variable: "--font-title",
});
const textFont = Figtree({ subsets: ["latin"], variable: "--font-text" });

export const metadata: Metadata = {
  title: texts.appName,
};

export const viewport: Viewport = {
  // The keyboard of the phone makes the page shorter instead of covering the field.
  interactiveWidget: "resizes-content",
};

export default async function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang={texts.language}
      data-theme={await currentTheme()}
      className={`${titleFont.variable} ${textFont.variable}`}
    >
      <body>{children}</body>
    </html>
  );
}
