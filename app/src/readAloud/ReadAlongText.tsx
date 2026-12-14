import { Fragment } from "react";
import type { ReadingPosition } from "./useReadAloud";
import { wordAt, wordSpans } from "./words";

/** The page's sentences, with the sentence and word being read aloud highlighted. */
export function ReadAlongText({ sentences, position }: { sentences: string[]; position: ReadingPosition | null }) {
  return (
    <div className="text">
      {sentences.map((s, i) => {
        const reading = position?.sentence === i;
        if (!reading || position.charIndex === null) {
          return (
            <p key={i} className={reading ? "reading" : undefined}>
              {s}
            </p>
          );
        }
        const spans = wordSpans(s);
        const current = wordAt(spans, position.charIndex);
        let cursor = 0;
        return (
          <p key={i} className="reading">
            {spans.map((w, j) => {
              const before = s.slice(cursor, w.start);
              cursor = w.end;
              return (
                <Fragment key={j}>
                  {before}
                  <span className={j === current ? "spoken" : undefined}>{s.slice(w.start, w.end)}</span>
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
