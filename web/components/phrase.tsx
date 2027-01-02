import { type Phrase, versionFor } from "@/lib/phrases/phrases";

import styles from "./phrase.module.css";
import { useTexts } from "./texts";

/** The phrase of today. Without it, there is nothing in its place. */
export function PhraseOfToday({ phrase }: { phrase: Phrase | null }) {
  const { language } = useTexts();
  if (!phrase) return null;
  const { wording, lang } = versionFor(phrase, language);
  const { text, author, work } = wording;

  return (
    <figure className={styles.phrase} lang={lang}>
      <q>{text}</q>
      {(author || work) && (
        <figcaption>
          {author}
          {author && work && ", "}
          {work && <cite>{work}</cite>}
        </figcaption>
      )}
    </figure>
  );
}
