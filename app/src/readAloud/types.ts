// A read-aloud source plays one page and reports where it is.
// Today the only source is the browser's text-to-speech (speech.ts). Recorded audio
// can be added later as another source with the same shape (e.g. an <audio> file
// plus word timings), without changing the reader.

export interface ReadAloudEvents {
  /** A sentence starts. Fires for every source, so sentence highlighting always works. */
  onSentence(sentence: number): void;
  /** A word starts, by its character offset in the sentence. Only fires where the source can tell. */
  onWord(sentence: number, charIndex: number): void;
  /** Reading finished, was stopped, or failed. */
  onEnd(): void;
}

export interface ReadAloudSource {
  /** False when this browser can't play this source; the reader hides the Play button. */
  readonly available: boolean;
  /** Read the sentences in order. Stops anything already playing first. */
  play(sentences: string[], events: ReadAloudEvents): void;
  stop(): void;
}
