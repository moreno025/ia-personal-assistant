"use client";

import Link from "next/link";
import {
  type ReactNode,
  type Ref,
  useEffect,
  useEffectEvent,
  useLayoutEffect,
  useReducer,
  useRef,
} from "react";

import {
  loadConversation,
  refreshConversation,
  retryMessage,
  sendMessage,
} from "@/lib/chat/client";
import {
  asksDeletion,
  asksPlan,
  canSend,
  EMPTY_CONVERSATION,
  type Message,
  pendingReview,
  reduceConversation,
  type Turn,
} from "@/lib/chat/conversation";
import { keepDraft, readDraft } from "@/lib/chat/draft";
import { onNotificationPressed } from "@/lib/push/push";

import styles from "./conversation.module.css";
import { Koi } from "./koi";
import { MessageField } from "./message-field";
import { PlanCard } from "./plan-card";
import { Reply, SpokenReply } from "./reply";
import { useTexts } from "./texts";

const NEAR_THE_END_PX = 40;

type Props = {
  field?: Ref<HTMLTextAreaElement>;
  /** Called when a reply ends, well or badly. */
  onReplyEnd?: () => void;
  /** Called for each review that is the last message, or when a notification is pressed. */
  onReview?: () => void;
};

export function Conversation({ field, onReplyEnd, onReview }: Props) {
  const texts = useTexts();
  const [state, dispatch] = useReducer(reduceConversation, EMPTY_CONVERSATION);
  const { history, messages, turn, draft } = state;
  const list = useRef<HTMLDivElement>(null);
  const followsEnd = useRef(true);
  const review = pendingReview(state);
  const showReview = useEffectEvent(() => onReview?.());
  const showPressed = useEffectEvent(() => {
    followsEnd.current = true;
    if (list.current) list.current.scrollTop = list.current.scrollHeight;
    showReview();
    void refreshConversation(dispatch);
  });

  useEffect(() => {
    dispatch({ type: "write", draft: readDraft() });
    void loadConversation(dispatch);
    const whenVisible = () => {
      if (document.visibilityState === "visible") {
        void refreshConversation(dispatch);
      }
    };
    document.addEventListener("visibilitychange", whenVisible);
    // A window behind another one was already visible, so it has no other warning.
    const stopListening = onNotificationPressed(() => showPressed());
    return () => {
      document.removeEventListener("visibilitychange", whenVisible);
      stopListening();
    };
  }, []);

  useEffect(() => {
    if (draft !== null) keepDraft(draft);
  }, [draft]);

  // Before the next effect, which moves to the end.
  useLayoutEffect(() => {
    if (review === null) return;
    followsEnd.current = true;
    showReview();
  }, [review]);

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
    void sendMessage(message, dispatch).then(onReplyEnd);
  }

  // The button that was pressed disappears, and the focus would be lost with it.
  function keepFocus() {
    list.current?.focus({ preventScroll: true });
  }

  function choose(message: string) {
    keepFocus();
    send(message);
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
            <MessageItem
              key={position}
              {...message}
              planActions={
                asksPlan(state) &&
                position === messages.length - 1 && (
                  <Choices texts={texts.chat.plan} onChoose={choose} />
                )
              }
            />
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
              void retryMessage(
                turn.message,
                state.lastStored,
                dispatch,
              ).then(onReplyEnd);
            }}
          />
        )}
        {asksDeletion(state) && (
          <Choices texts={texts.chat.deletion} onChoose={choose} />
        )}
      </div>
      <div role="status" className="visually-hidden">
        {state.announcement && <SpokenReply text={state.announcement} />}
        {state.announcement && asksPlan(state) && (
          <p>{texts.chat.plan.announcement}</p>
        )}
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

type MessageItemProps = Message & { planActions?: ReactNode };

function MessageItem({
  role,
  text,
  incomplete,
  plan,
  planActions,
}: MessageItemProps) {
  const texts = useTexts();
  return (
    <li className={role === "user" ? styles.user : styles.assistant}>
      <span className="visually-hidden">{texts.chat[role]}</span>
      {role === "user" ? (
        <p className={styles.written}>{text}</p>
      ) : (
        <Reply text={text} />
      )}
      {plan && <PlanCard plan={plan} actions={planActions} />}
      {incomplete && <p className={styles.incomplete}>{texts.chat.incomplete}</p>}
    </li>
  );
}

type ChoicesProps = {
  texts: Record<"confirm" | "confirmMessage" | "keep" | "keepMessage", string>;
  onChoose: (message: string) => void;
};

function Choices({ texts, onChoose }: ChoicesProps) {
  return (
    <div className={styles.choices}>
      <button
        type="button"
        className={styles.primary}
        onClick={() => onChoose(texts.confirmMessage)}
      >
        {texts.confirm}
      </button>
      <button
        type="button"
        className={styles.secondary}
        onClick={() => onChoose(texts.keepMessage)}
      >
        {texts.keep}
      </button>
    </div>
  );
}

type FailedTurnProps = {
  turn: Extract<Turn, { status: "failed" }>;
  onRetry: () => void;
};

function FailedTurn({ turn, onRetry }: FailedTurnProps) {
  const texts = useTexts();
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
