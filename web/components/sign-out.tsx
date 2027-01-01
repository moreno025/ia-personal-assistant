"use client";

import { useFormStatus } from "react-dom";

import { signOut } from "@/app/login/actions";
import { deleteDraft } from "@/lib/chat/draft";
import { forgetDevice } from "@/lib/push/push";

import styles from "./sign-out.module.css";
import { useTexts } from "./texts";

export function SignOut() {
  return (
    <form
      action={async () => {
        // First, because without a session the API does not accept it.
        await forgetDevice();
        await signOut();
      }}
      onSubmit={deleteDraft}
    >
      <SubmitButton />
    </form>
  );
}

function SubmitButton() {
  const texts = useTexts();
  const { pending } = useFormStatus();
  return (
    <button type="submit" className={styles.button} disabled={pending}>
      {texts.signOut}
    </button>
  );
}
