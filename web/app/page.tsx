import { Home } from "@/components/home";
import { Landscape } from "@/components/landscape";
import { currentTheme } from "@/lib/server/theme";

export default async function HomePage() {
  return <Home theme={await currentTheme()} landscape={<Landscape />} />;
}
