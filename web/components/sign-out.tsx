"use client";

import { signOut } from "@/app/login/actions";
import { deleteDraft } from "@/lib/chat/draft";

import styles from "./sign-out.module.css";
import { useTexts } from "./texts";

export function SignOut() {
  const texts = useTexts();
  return (
    <form action={signOut} onSubmit={deleteDraft}>
      <button type="submit" className={styles.button}>
        {texts.signOut}
      </button>
    </form>
  );
}
