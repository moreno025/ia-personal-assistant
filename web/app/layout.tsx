import type { Metadata, Viewport } from "next";
import { Figtree, Shippori_Mincho } from "next/font/google";

import { TextsProvider } from "@/components/texts";
import { currentLanguage } from "@/lib/server/language";
import { currentTheme } from "@/lib/server/theme";
import { textsFor } from "@/lib/texts";

import "./globals.css";

const titleFont = Shippori_Mincho({
  weight: "600",
  subsets: ["latin"],
  variable: "--font-title",
});
const textFont = Figtree({ subsets: ["latin"], variable: "--font-text" });

export async function generateMetadata(): Promise<Metadata> {
  return { title: textsFor(await currentLanguage()).appName };
}

export const viewport: Viewport = {
  // The keyboard of the phone makes the page shorter instead of covering the field.
  interactiveWidget: "resizes-content",
};

export default async function RootLayout({ children }: LayoutProps<"/">) {
  const language = await currentLanguage();

  return (
    <html
      lang={language}
      data-theme={await currentTheme()}
      className={`${titleFont.variable} ${textFont.variable}`}
    >
      <body>
        <TextsProvider language={language}>{children}</TextsProvider>
      </body>
    </html>
  );
}
