"use client";

import Link from "next/link";
import { useEffect, useLayoutEffect, useReducer, useRef } from "react";

import { loadConversation, retryMessage, sendMessage } from "@/lib/chat/client";
import {
  asksDeletion,
  canSend,
  EMPTY_CONVERSATION,
  type Message,
  reduceConversation,
  type Turn,
} from "@/lib/chat/conversation";
import { keepDraft, readDraft } from "@/lib/chat/draft";
import { texts } from "@/lib/texts";

import styles from "./conversation.module.css";
import { MessageField } from "./message-field";
import { Reply } from "./reply";

const NEAR_THE_END_PX = 40;

export function Conversation() {
  const [state, dispatch] = useReducer(reduceConversation, EMPTY_CONVERSATION);
  const { history, messages, turn, draft } = state;
  const list = useRef<HTMLDivElement>(null);
  const followsEnd = useRef(true);

  useEffect(() => {
    dispatch({ type: "write", draft: readDraft() });
    void loadConversation(dispatch);
  }, []);

  useEffect(() => {
    if (draft !== null) keepDraft(draft);
  }, [draft]);

  useLayoutEffect(() => {
    if (list.current && followsEnd.current) {
      list.current.scrollTop = list.current.scrollHeight;
    }
  }, [state]);

  function rememberPosition() {
    if (!list.current) return;
    const { scrollHeight, scrollTop, clientHeight } = list.current;
    followsEnd.current =
      scrollHeight - scrollTop - clientHeight < NEAR_THE_END_PX;
  }

  function send(message: string) {
    followsEnd.current = true;
    void sendMessage(message, dispatch);
  }

  const isEmpty =
    history === "ready" && messages.length === 0 && turn.status === "idle";

  return (
    <div className={styles.conversation}>
      <div
        ref={list}
        className={styles.messages}
        role="region"
        aria-label={texts.chat.title}
        tabIndex={0}
        onScroll={rememberPosition}
      >
        {history === "loading" && turn.status !== "expired" && (
          <p role="status">{texts.chat.loading}</p>
        )}
        {history === "unavailable" && turn.status !== "expired" && (
          <div role="alert">
            <p>{texts.chat.loadFailed}</p>
            <button type="button" onClick={() => void loadConversation(dispatch)}>
              {texts.chat.loadAgain}
            </button>
          </div>
        )}
        {isEmpty && <p>{texts.chat.empty}</p>}
        <ol className={styles.list}>
          {messages.map((message, position) => (
            <MessageItem key={position} {...message} />
          ))}
          {"message" in turn && <MessageItem role="user" text={turn.message} />}
          {"text" in turn && turn.text && (
            <MessageItem
              role="assistant"
              text={turn.text}
              incomplete={turn.status === "failed"}
            />
          )}
        </ol>
        {turn.status === "replying" && !turn.text && (
          <p role="status">{texts.chat.thinking}</p>
        )}
        {turn.status === "failed" && (
          <FailedTurn
            turn={turn}
            onRetry={() =>
              void retryMessage(turn.message, state.lastStored, dispatch)
            }
          />
        )}
        {asksDeletion(state) && (
          <p>
            <button
              type="button"
              onClick={() => send(texts.chat.deletion.confirmMessage)}
            >
              {texts.chat.deletion.confirm}
            </button>
            <button
              type="button"
              onClick={() => send(texts.chat.deletion.keepMessage)}
            >
              {texts.chat.deletion.keep}
            </button>
          </p>
        )}
      </div>
      {turn.status === "expired" && (
        <p role="alert">
          {texts.chat.expired}{" "}
          <Link href="/login" prefetch={false}>
            {texts.chat.signIn}
          </Link>
        </p>
      )}
      <MessageField
        draft={draft ?? ""}
        canSend={canSend(state)}
        onWrite={(written) => dispatch({ type: "write", draft: written })}
        onSend={(message) => {
          dispatch({ type: "write", draft: "" });
          send(message);
        }}
      />
    </div>
  );
}

function MessageItem({ role, text, incomplete }: Message) {
  return (
    <li>
      <span className={styles.author}>{texts.chat[role]}</span>
      {role === "user" ? (
        <p className={styles.written}>{text}</p>
      ) : (
        <Reply text={text} />
      )}
      {incomplete && <p>{texts.chat.incomplete}</p>}
    </li>
  );
}

type FailedTurnProps = {
  turn: Extract<Turn, { status: "failed" }>;
  onRetry: () => void;
};

function FailedTurn({ turn, onRetry }: FailedTurnProps) {
  return (
    <div>
      <p role="alert">
        {texts.chat.failures[turn.reason]}
        {turn.changesSaved && ` ${texts.chat.changesSaved}`}
      </p>
      <button type="button" disabled={turn.retrying} onClick={onRetry}>
        {turn.retrying ? texts.chat.retrying : texts.chat.retry}
      </button>
    </div>
  );
}
