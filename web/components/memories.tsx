import Link from "next/link";
import {
  type SubmitEvent,
  useEffect,
  useId,
  useReducer,
  useRef,
  useState,
} from "react";
import { flushSync } from "react-dom";

import {
  correctMemory,
  deleteMemory,
  loadMemories,
} from "@/lib/memories/client";
import {
  EMPTY_MEMORIES,
  KINDS,
  type Memory,
  type MemoryChange,
  type MemoryKind,
  type Problem,
  reduceMemories,
} from "@/lib/memories/memories";

import day from "./day.module.css";
import { DeleteConfirmation } from "./delete-confirmation";
import styles from "./memories.module.css";
import settings from "./settings.module.css";
import { useTexts } from "./texts";

type Action = "correct" | "delete";

const buttonId = (action: Action, id: string) => `${action}-${id}`;

/** Loads the memories each time that it appears: they also change by talking. */
export function Memories() {
  const texts = useTexts().settings.memories;
  const [state, dispatch] = useReducer(reduceMemories, EMPTY_MEMORIES);
  const [open, setOpen] = useState<{ id: string; action: Action } | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const { load, remembered, saving, problem, gone } = state;

  useEffect(() => {
    let shown = true;
    void loadMemories((event) => {
      if (shown) dispatch(event);
    });
    return () => {
      shown = false;
    };
  }, []);

  function show(id: string, action: Action) {
    if (saving) return;
    dispatch({ type: "forget-problem" });
    setOpen({ id, action });
  }

  /** What was open disappears with its focus: give it to its button, or the title. */
  function close(id: string, action: Action) {
    flushSync(() => {
      dispatch({ type: "forget-problem" });
      setOpen(null);
    });
    (document.getElementById(buttonId(action, id)) ?? heading.current)?.focus();
  }

  async function correct(id: string, change: MemoryChange) {
    if (!saving && (await correctMemory(id, change, dispatch))) {
      close(id, "correct");
    }
  }

  async function remove(id: string) {
    if (!saving && (await deleteMemory(id, dispatch))) close(id, "delete");
  }

  function item(memory: Memory) {
    const { id, content, reason } = memory;
    const action = open?.id === id ? open.action : null;
    const notice = problem?.id === id ? problem.reason : null;
    if (action === "correct") {
      return (
        <MemoryForm
          memory={memory}
          saving={saving}
          problem={notice}
          onSave={(change) => void correct(id, change)}
          onCancel={() => close(id, "correct")}
        />
      );
    }
    return (
      <>
        <p>{content}</p>
        {reason && <p className={settings.scope}>{texts.because(reason)}</p>}
        <ProblemNotice problem={notice} />
        {action === "delete" ? (
          <DeleteConfirmation
            question={texts.confirmDelete(content)}
            saving={saving}
            onConfirm={() => void remove(id)}
            onKeep={() => close(id, "delete")}
          />
        ) : (
          <div className={styles.actions}>
            {(["correct", "delete"] as const).map((name) => (
              <button
                key={name}
                id={buttonId(name, id)}
                type="button"
                aria-label={texts.actionOn(texts[name], content)}
                aria-disabled={saving}
                onClick={() => show(id, name)}
              >
                {texts[name]}
              </button>
            ))}
          </div>
        )}
      </>
    );
  }

  return (
    <section className={settings.group} aria-labelledby="memories">
      <h3 id="memories" ref={heading} tabIndex={-1}>
        {texts.title}
      </h3>
      <p className={settings.scope}>{texts.scope}</p>
      {load === "loading" && <p role="status">{texts.loading}</p>}
      {load === "failed" && (
        <div role="alert" className={settings.notice}>
          <p>{texts.loadFailed}</p>
          <button
            type="button"
            className={settings.primary}
            onClick={() => {
              heading.current?.focus({ preventScroll: true });
              void loadMemories(dispatch);
            }}
          >
            {texts.loadAgain}
          </button>
        </div>
      )}
      {load === "expired" && <ProblemNotice problem="expired" />}
      <p role="status" className={gone ? settings.notice : undefined}>
        {gone && texts.gone}
      </p>
      {remembered && (
        <p>{texts.count(remembered.memories.length, remembered.limit)}</p>
      )}
      {remembered?.memories.length === 0 && <p>{texts.empty}</p>}
      {KINDS.map((kind) => {
        const memories = remembered?.memories.filter(
          (memory) => memory.kind === kind,
        );
        if (!memories?.length) return null;
        return (
          <section key={kind} aria-labelledby={`memories-${kind}`}>
            <h4 id={`memories-${kind}`} className={styles.kind}>
              {texts.groups[kind]}
            </h4>
            <ul className={styles.list}>
              {memories.map((memory) => (
                <li key={memory.id}>{item(memory)}</li>
              ))}
            </ul>
          </section>
        );
      })}
    </section>
  );
}

function ProblemNotice({ problem }: { problem: Problem | null }) {
  const texts = useTexts().settings.memories;
  return (
    <div role="alert" className={problem ? settings.notice : undefined}>
      {problem && <p>{texts.problems[problem]}</p>}
      {problem === "expired" && (
        <Link href="/login" prefetch={false} className={settings.primary}>
          {texts.signIn}
        </Link>
      )}
    </div>
  );
}

type FormProps = {
  memory: Memory;
  saving: boolean;
  problem: Problem | null;
  onSave: (change: MemoryChange) => void;
  onCancel: () => void;
};

function MemoryForm({ memory, saving, problem, onSave, onCancel }: FormProps) {
  const texts = useTexts().settings.memories;
  const [content, setContent] = useState(memory.content);
  const [reason, setReason] = useState(memory.reason ?? "");
  const [kind, setKind] = useState(memory.kind);
  const first = useRef<HTMLTextAreaElement>(null);
  const hint = useId();

  // The button that was pressed has disappeared.
  useEffect(() => first.current?.focus(), []);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    onSave({ kind, content, reason: reason.trim() || null });
  }

  return (
    <form
      className={styles.form}
      aria-label={texts.actionOn(texts.correct, memory.content)}
      noValidate
      onSubmit={submit}
    >
      <label className={settings.field}>
        {texts.form.content}
        <textarea
          ref={first}
          rows={5}
          value={content}
          aria-describedby={hint}
          onChange={(event) => setContent(event.target.value)}
        />
      </label>
      <label className={settings.field}>
        {texts.form.reason}
        <textarea
          rows={2}
          value={reason}
          aria-describedby={hint}
          onChange={(event) => setReason(event.target.value)}
        />
      </label>
      <p id={hint} className={settings.scope}>
        {texts.form.hint}
      </p>
      <label className={settings.field}>
        {texts.form.kind}
        <select
          value={kind}
          onChange={(event) => setKind(event.target.value as MemoryKind)}
        >
          {KINDS.map((name) => (
            <option key={name} value={name}>
              {texts.groups[name]}
            </option>
          ))}
        </select>
      </label>
      <ProblemNotice problem={problem} />
      <div className={day.buttons}>
        <button type="submit" className={day.primary} aria-disabled={saving}>
          {saving ? texts.form.saving : texts.form.save}
        </button>
        <button type="button" className={day.secondary} onClick={onCancel}>
          {texts.form.cancel}
        </button>
      </div>
    </form>
  );
}
