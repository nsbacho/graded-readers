import { useEffect, useState } from "react";
import { SpeechSource } from "./speech";
import type { ReadAloudSource } from "./types";

export interface ReadingPosition {
  sentence: number;
  /** Character offset of the current word in the sentence, or null if the source can't tell. */
  charIndex: number | null;
}

// One shared source for the app. Swap this line for a recorded-audio source later.
const source: ReadAloudSource = new SpeechSource();

/**
 * Read-aloud state for one page. Reading stops when the page changes or the reader closes.
 * `pageKey` should change whenever the page does.
 */
export function useReadAloud(sentences: string[], pageKey: string) {
  const [position, setPosition] = useState<ReadingPosition | null>(null);
  const playing = position !== null;

  useEffect(() => {
    setPosition(null);
    return () => source.stop();
  }, [pageKey]);

  return {
    available: source.available,
    playing,
    position,
    play() {
      source.play(sentences, {
        onSentence: (sentence) => setPosition({ sentence, charIndex: null }),
        onWord: (sentence, charIndex) => setPosition({ sentence, charIndex }),
        onEnd: () => setPosition(null),
      });
    },
    stop() {
      source.stop();
      setPosition(null);
    },
  };
}
