import { Home } from "@/components/home";
import { Landscape } from "@/components/landscape";
import { currentLanguage } from "@/lib/server/language";
import { currentTheme } from "@/lib/server/theme";
import { currentVersion } from "@/lib/server/version";
import { textsFor } from "@/lib/texts";

export default async function HomePage() {
  const { landscape } = textsFor(await currentLanguage());

  return (
    <Home
      theme={await currentTheme()}
      version={currentVersion()}
      landscape={<Landscape label={landscape} />}
    />
  );
}
