import { useEffect, useRef } from "react";

import styles from "./day.module.css";
import { useTexts } from "./texts";

type Props = {
  title: string;
  saving: boolean;
  onConfirm: () => void;
  onKeep: () => void;
};

export function DeleteConfirmation({ title, saving, onConfirm, onKeep }: Props) {
  const texts = useTexts();
  const keep = useRef<HTMLButtonElement>(null);
  const question = texts.agenda.confirmDelete(title);

  // The button that was pressed has disappeared.
  useEffect(() => keep.current?.focus({ preventScroll: true }), []);

  return (
    <div role="group" aria-label={question} className={styles.confirmation}>
      <p>{question}</p>
      <div className={styles.buttons}>
        <button
          type="button"
          className={styles.primary}
          aria-disabled={saving}
          onClick={() => {
            if (!saving) onConfirm();
          }}
        >
          {texts.agenda.delete}
        </button>
        <button
          ref={keep}
          type="button"
          className={styles.secondary}
          onClick={onKeep}
        >
          {texts.agenda.keep}
        </button>
      </div>
    </div>
  );
}
