// Splits a sentence into words with their character offsets, so a speech
// boundary event (which gives a character offset) can be matched to a word.

export interface WordSpan {
  start: number;
  end: number;
}

const WORD = /[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*/g;

export function wordSpans(sentence: string): WordSpan[] {
  return [...sentence.matchAll(WORD)].map((m) => ({ start: m.index, end: m.index + m[0].length }));
}

/** The word at a character offset, or the next word after it; -1 if none. */
export function wordAt(spans: WordSpan[], charIndex: number): number {
  return spans.findIndex((w) => charIndex < w.end);
}
