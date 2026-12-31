import type { KeyboardEvent, Ref, SubmitEvent } from "react";

import styles from "./conversation.module.css";
import { useTexts } from "./texts";

const MAX_LENGTH = 4000;

type Props = {
  field?: Ref<HTMLTextAreaElement>;
  draft: string;
  canSend: boolean;
  onWrite: (draft: string) => void;
  onSend: (message: string) => void;
};

export function MessageField({
  field,
  draft,
  canSend,
  onWrite,
  onSend,
}: Props) {
  const texts = useTexts();
  const message = draft.trim();
  // The API counts characters, and `length` counts two for an emoji.
  const length = [...message].length;
  const tooLong = length > MAX_LENGTH;
  const sendable = canSend && length > 0 && !tooLong;

  function submit(event: SubmitEvent) {
    event.preventDefault();
    if (sendable) onSend(message);
  }

  function sendWithEnter(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) {
      return;
    }
    event.preventDefault();
    event.currentTarget.form?.requestSubmit();
  }

  return (
    <form className={styles.form} onSubmit={submit}>
      <label htmlFor="message" className="visually-hidden">
        {texts.chat.field}
      </label>
      <div className={styles.field}>
        <textarea
          ref={field}
          id="message"
          rows={1}
          placeholder={texts.chat.placeholder}
          value={draft}
          aria-invalid={tooLong}
          aria-describedby="message-limit"
          onChange={(event) => onWrite(event.target.value)}
          onKeyDown={sendWithEnter}
        />
        <button
          type="submit"
          className={styles.send}
          aria-label={texts.chat.send}
          title={texts.chat.send}
          disabled={!sendable}
        >
          <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true">
            <path
              d="M10 16V4M4.5 9.5 10 4l5.5 5.5"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </button>
      </div>
      <p id="message-limit" role="status">
        {tooLong && texts.chat.tooLong(length, MAX_LENGTH)}
      </p>
    </form>
  );
}
