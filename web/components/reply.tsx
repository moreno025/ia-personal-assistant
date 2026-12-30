import Markdown, { type Components } from "react-markdown";

const COMPONENTS: Components = {
  // Loading an image would tell another server what the message contains.
  img: ({ alt }) => alt,
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noopener noreferrer">
      {children}
    </a>
  ),
};

/** Text of the assistant, with its formatting and without its HTML. */
export function Reply({ text }: { text: string }) {
  return <Markdown components={COMPONENTS}>{text}</Markdown>;
}

/** The same text without formatting, for the screen reader to announce it. */
export function SpokenReply({ text }: { text: string }) {
  return (
    <Markdown allowedElements={[]} unwrapDisallowed>
      {text}
    </Markdown>
  );
}
