import { Fragment } from "react";
import type { TapWord, TargetWord } from "../book";
import { findTapWord } from "../TapWords";
import type { ReadingPosition } from "./useReadAloud";
import { wordAt, wordSpans } from "./words";

/**
 * The page's sentences. Target words (yellow) and glossed words (purple) are tap-a-word buttons; while the page is read
 * aloud, the sentence and (where the voice reports it) the word being spoken are highlighted.
 */
export function ReadAlongText({
  sentences,
  position,
  targets,
  glossed,
  onTap,
}: {
  sentences: string[];
  position: ReadingPosition | null;
  targets: TargetWord[];
  glossed: TargetWord[];
  onTap: (t: TapWord) => void;
}) {
  return (
    <div className="text">
      {sentences.map((s, i) => {
        const reading = position?.sentence === i;
        const spans = wordSpans(s);
        const current = reading && position.charIndex !== null ? wordAt(spans, position.charIndex) : -1;
        // Keep the text exactly as written: the bits between words are copied as they are.
        let cursor = 0;
        return (
          <p key={i} className={reading ? "reading" : undefined}>
            {spans.map((w, j) => {
              const before = s.slice(cursor, w.start);
              const text = s.slice(w.start, w.end);
              cursor = w.end;
              const spoken = j === current ? "spoken" : "";
              const t = findTapWord(text, targets, glossed);
              return (
                <Fragment key={j}>
                  {before}
                  {t ? (
                    <button type="button" className={`target-word ${t.kind === "glossed" ? "glossed" : ""} ${spoken}`.replace(/\s+/g, " ").trim()} onClick={() => onTap(t)}>
                      {text}
                    </button>
                  ) : spoken ? (
                    <span className="spoken">{text}</span>
                  ) : (
                    text
                  )}
                </Fragment>
              );
            })}
            {s.slice(cursor)}
          </p>
        );
      })}
    </div>
  );
}
