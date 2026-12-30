import type { KeyboardEvent, SubmitEvent } from "react";

import { texts } from "@/lib/texts";

import styles from "./conversation.module.css";

const MAX_LENGTH = 4000;

type Props = {
  draft: string;
  canSend: boolean;
  onWrite: (draft: string) => void;
  onSend: (message: string) => void;
};

export function MessageField({ draft, canSend, onWrite, onSend }: Props) {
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
    <form onSubmit={submit}>
      <label htmlFor="message">{texts.chat.field}</label>
      <textarea
        id="message"
        className={styles.field}
        rows={3}
        value={draft}
        aria-invalid={tooLong}
        aria-describedby="message-limit"
        onChange={(event) => onWrite(event.target.value)}
        onKeyDown={sendWithEnter}
      />
      <p id="message-limit" role="status">
        {tooLong && texts.chat.tooLong(length, MAX_LENGTH)}
      </p>
      <button type="submit" disabled={!sendable}>
        {texts.chat.send}
      </button>
    </form>
  );
}
