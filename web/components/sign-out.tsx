"use client";

import { signOut } from "@/app/login/actions";
import { deleteDraft } from "@/lib/chat/draft";
import { texts } from "@/lib/texts";

import styles from "./sign-out.module.css";

export function SignOut() {
  return (
    <form action={signOut} onSubmit={deleteDraft}>
      <button type="submit" className={styles.button}>
        {texts.signOut}
      </button>
    </form>
  );
}
