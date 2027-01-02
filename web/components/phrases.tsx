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
  addPhrase,
  correctPhrase,
  deletePhrase,
  loadPhrases,
} from "@/lib/phrases/client";
import {
  EMPTY_PHRASES,
  type Phrase,
  type PhraseChange,
  type Problem,
  reducePhrases,
  versionFor,
  type Wording,
} from "@/lib/phrases/phrases";

import day from "./day.module.css";
import { DeleteConfirmation } from "./delete-confirmation";
import memories from "./memories.module.css";
import styles from "./phrases.module.css";
import settings from "./settings.module.css";
import { useTexts } from "./texts";

type Action = "correct" | "delete";

const buttonId = (action: Action, id: string) => `${action}-${id}`;

/** Loads the phrases each time that it appears: another device can change them. */
export function Phrases() {
  const { language, settings: panel } = useTexts();
  const texts = panel.phrases;
  const [state, dispatch] = useReducer(reducePhrases, EMPTY_PHRASES);
  const [open, setOpen] = useState<{ id: string; action: Action } | null>(null);
  const [added, setAdded] = useState(0);
  const heading = useRef<HTMLHeadingElement>(null);
  const { load, list, saving, problem, gone } = state;

  useEffect(() => {
    let shown = true;
    void loadPhrases((event) => {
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

  async function add(phrase: Wording) {
    if (!saving && (await addPhrase(phrase, dispatch))) {
      setAdded((count) => count + 1);
    }
  }

  async function correct(id: string, change: PhraseChange) {
    if (!saving && (await correctPhrase(id, change, dispatch))) {
      close(id, "correct");
    }
  }

  async function remove(id: string) {
    if (!saving && (await deletePhrase(id, dispatch))) close(id, "delete");
  }

  function item(phrase: Phrase) {
    const { id } = phrase;
    const { wording, lang } = versionFor(phrase, language);
    const { text, author, work } = wording;
    const action = open?.id === id ? open.action : null;
    const notice = problem?.id === id ? problem.reason : null;
    if (action === "correct") {
      return (
        <PhraseForm
          name={texts.actionOn(texts.correct, text)}
          phrase={phrase}
          focused
          saving={saving}
          problem={notice}
          onSave={(change) => void correct(id, change)}
          onCancel={() => close(id, "correct")}
        />
      );
    }
    return (
      <>
        <p lang={lang}>{text}</p>
        {(author || work) && (
          <p lang={lang} className={settings.scope}>
            {[author, work].filter(Boolean).join(", ")}
          </p>
        )}
        <ProblemNotice problem={notice} />
        {action === "delete" ? (
          <DeleteConfirmation
            question={texts.confirmDelete(text)}
            saving={saving}
            onConfirm={() => void remove(id)}
            onKeep={() => close(id, "delete")}
          />
        ) : (
          <div className={memories.actions}>
            {(["correct", "delete"] as const).map((name) => (
              <button
                key={name}
                id={buttonId(name, id)}
                type="button"
                aria-label={texts.actionOn(texts[name], text)}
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
    <section className={settings.group} aria-labelledby="phrases">
      <h3 id="phrases" ref={heading} tabIndex={-1}>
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
              void loadPhrases(dispatch);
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
      {list && (
        <>
          {/* Another key empties the form for the next one. */}
          <PhraseForm
            key={added}
            name={texts.add}
            focused={added > 0}
            saving={saving}
            problem={problem?.id === null ? problem.reason : null}
            onSave={(phrase) => void add(phrase)}
          />
          <p>{texts.count(list.phrases.length, list.limit)}</p>
          {list.phrases.length === 0 && <p>{texts.empty}</p>}
          <ul className={memories.list}>
            {list.phrases.map((phrase) => (
              <li key={phrase.id}>{item(phrase)}</li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

function ProblemNotice({ problem }: { problem: Problem | null }) {
  const texts = useTexts().settings.phrases;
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

/** What is written in the three fields of a version. */
type Draft = { text: string; author: string; work: string };

const draftOf = (wording?: Wording | null): Draft => ({
  text: wording?.text ?? "",
  author: wording?.author ?? "",
  work: wording?.work ?? "",
});

const wordingOf = ({ text, author, work }: Draft): Wording => ({
  text,
  author: author.trim() || null,
  work: work.trim() || null,
});

type FormProps = {
  name: string;
  /** The phrase to correct. Without it, the form adds a new one. */
  phrase?: Phrase;
  focused: boolean;
  saving: boolean;
  problem: Problem | null;
  onSave: (change: PhraseChange) => void;
  onCancel?: () => void;
};

function PhraseForm({
  name,
  phrase,
  focused,
  saving,
  problem,
  onSave,
  onCancel,
}: FormProps) {
  const texts = useTexts().settings.phrases;
  const [original, setOriginal] = useState(() => draftOf(phrase));
  const [english, setEnglish] = useState(() => draftOf(phrase?.english));
  const form = useRef<HTMLFormElement>(null);
  const hint = useId();

  // What had the focus has disappeared.
  useEffect(() => {
    if (focused) form.current?.querySelector("textarea")?.focus();
  }, [focused]);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    onSave({
      ...wordingOf(original),
      ...(phrase?.english && { english: wordingOf(english) }),
    });
  }

  return (
    <form
      ref={form}
      className={memories.form}
      aria-label={name}
      noValidate
      onSubmit={submit}
    >
      {phrase?.english ? (
        <>
          <fieldset className={styles.versions}>
            <legend>{texts.form.original}</legend>
            <Fields draft={original} hint={hint} onChange={setOriginal} />
          </fieldset>
          <fieldset className={styles.versions}>
            <legend>{texts.form.english}</legend>
            <Fields draft={english} hint={hint} onChange={setEnglish} />
          </fieldset>
        </>
      ) : (
        <Fields draft={original} hint={hint} onChange={setOriginal} />
      )}
      <p id={hint} className={settings.scope}>
        {texts.form.hint}
      </p>
      <ProblemNotice problem={problem} />
      <div className={day.buttons}>
        <button type="submit" className={day.primary} aria-disabled={saving}>
          {saving ? texts.form.saving : phrase ? texts.form.save : texts.add}
        </button>
        {onCancel && (
          <button type="button" className={day.secondary} onClick={onCancel}>
            {texts.form.cancel}
          </button>
        )}
      </div>
    </form>
  );
}

type FieldsProps = {
  draft: Draft;
  hint: string;
  onChange: (draft: Draft) => void;
};

function Fields({ draft, hint, onChange }: FieldsProps) {
  const texts = useTexts().settings.phrases.form;
  return (
    <>
      <label className={settings.field}>
        {texts.text}
        <textarea
          rows={3}
          value={draft.text}
          aria-describedby={hint}
          onChange={(event) => onChange({ ...draft, text: event.target.value })}
        />
      </label>
      {(["author", "work"] as const).map((name) => (
        <label key={name} className={settings.field}>
          {texts[name]}
          <input
            value={draft[name]}
            autoComplete="off"
            aria-describedby={hint}
            onChange={(event) =>
              onChange({ ...draft, [name]: event.target.value })
            }
          />
        </label>
      ))}
    </>
  );
}
