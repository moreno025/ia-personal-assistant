"use client";

import { useEffect, useState } from "react";

import { askVersion, isNewVersion, openNewVersion } from "@/lib/version";

import styles from "./new-version.module.css";
import { useTexts } from "./texts";

type Props = { version: string; className?: string };

/** Offers to update when the user returns. It never reloads on its own. */
export function NewVersion({ version, className }: Props) {
  const texts = useTexts();
  const [isNew, setIsNew] = useState(false);

  useEffect(() => {
    let last = 0;
    async function check() {
      if (document.visibilityState !== "visible") return;
      const request = ++last;
      const answer = await askVersion();
      if (request === last) setIsNew(isNewVersion(version, answer));
    }
    const onReturn = () => void check();
    document.addEventListener("visibilitychange", onReturn);
    return () => {
      last = -1;
      document.removeEventListener("visibilitychange", onReturn);
    };
  }, [version]);

  // It is always in the page: a screen reader only announces what changes inside.
  return (
    <div role="status" className={className}>
      {isNew && (
        <div className={styles.notice}>
          <p>{texts.newVersion.notice}</p>
          <button type="button" className={styles.update} onClick={openNewVersion}>
            {texts.newVersion.update}
          </button>
        </div>
      )}
    </div>
  );
}
