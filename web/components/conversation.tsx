"use client";

import Link from "next/link";
import {
  type Ref,
  useEffect,
  useLayoutEffect,
  useReducer,
  useRef,
} from "react";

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
import { Koi } from "./koi";
import { MessageField } from "./message-field";
import { Reply, SpokenReply } from "./reply";

const NEAR_THE_END_PX = 40;

type Props = { field?: Ref<HTMLTextAreaElement> };

export function Conversation({ field }: Props) {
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

  // The button that was pressed disappears, and the focus would be lost with it.
  function keepFocus() {
    list.current?.focus({ preventScroll: true });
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
          <div role="alert" className={styles.notice}>
            <p>{texts.chat.loadFailed}</p>
            <button
              type="button"
              className={styles.primary}
              onClick={() => {
                keepFocus();
                void loadConversation(dispatch);
              }}
            >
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
        <div role="status">
          {turn.status === "replying" && !turn.text && (
            <p className={styles.thinking}>
              <Koi moving />
              {texts.chat.thinking}
            </p>
          )}
        </div>
        {turn.status === "failed" && (
          <FailedTurn
            turn={turn}
            onRetry={() => {
              keepFocus();
              void retryMessage(turn.message, state.lastStored, dispatch);
            }}
          />
        )}
        {asksDeletion(state) && (
          <div className={styles.choices}>
            <button
              type="button"
              className={styles.primary}
              onClick={() => {
                keepFocus();
                send(texts.chat.deletion.confirmMessage);
              }}
            >
              {texts.chat.deletion.confirm}
            </button>
            <button
              type="button"
              className={styles.secondary}
              onClick={() => {
                keepFocus();
                send(texts.chat.deletion.keepMessage);
              }}
            >
              {texts.chat.deletion.keep}
            </button>
          </div>
        )}
      </div>
      <div role="status" className="visually-hidden">
        {state.announcement && <SpokenReply text={state.announcement} />}
      </div>
      {turn.status === "expired" && (
        <div role="alert" className={`${styles.notice} ${styles.expired}`}>
          <p>{texts.chat.expired}</p>
          <Link href="/login" prefetch={false} className={styles.primary}>
            {texts.chat.signIn}
          </Link>
        </div>
      )}
      <MessageField
        field={field}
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
    <li className={role === "user" ? styles.user : styles.assistant}>
      <span className="visually-hidden">{texts.chat[role]}</span>
      {role === "user" ? (
        <p className={styles.written}>{text}</p>
      ) : (
        <Reply text={text} />
      )}
      {incomplete && <p className={styles.incomplete}>{texts.chat.incomplete}</p>}
    </li>
  );
}

type FailedTurnProps = {
  turn: Extract<Turn, { status: "failed" }>;
  onRetry: () => void;
};

function FailedTurn({ turn, onRetry }: FailedTurnProps) {
  return (
    <div className={styles.notice}>
      <p role="alert">
        {texts.chat.failures[turn.reason]}
        {turn.changesSaved && ` ${texts.chat.changesSaved}`}
      </p>
      <button
        type="button"
        className={styles.primary}
        disabled={turn.retrying}
        onClick={onRetry}
      >
        {turn.retrying ? texts.chat.retrying : texts.chat.retry}
      </button>
    </div>
  );
}
