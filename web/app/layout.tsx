import type { Metadata } from "next";

import { texts } from "@/lib/texts";

export const metadata: Metadata = {
  title: texts.appName,
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
