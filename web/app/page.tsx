import { texts } from "@/lib/texts";

import { signOut } from "./login/actions";

export default function Home() {
  return (
    <main>
      <h1>{texts.appName}</h1>
      <form action={signOut}>
        <button type="submit">{texts.signOut}</button>
      </form>
    </main>
  );
}
