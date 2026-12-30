"use client";

import { signOut } from "@/app/login/actions";
import { deleteDraft } from "@/lib/chat/draft";
import { texts } from "@/lib/texts";

export function SignOut() {
  return (
    <form action={signOut} onSubmit={deleteDraft}>
      <button type="submit">{texts.signOut}</button>
    </form>
  );
}
