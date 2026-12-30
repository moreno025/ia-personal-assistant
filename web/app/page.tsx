import { Conversation } from "@/components/conversation";
import { SignOut } from "@/components/sign-out";
import { texts } from "@/lib/texts";

export default function Home() {
  return (
    <main>
      <h1>{texts.appName}</h1>
      <SignOut />
      <Conversation />
    </main>
  );
}
