// Types for a book file, matching content/schema/book.schema.yaml (schema_version 2).
// Only the fields the app uses are listed.
export interface Page {
  page: number;
  sentences: string[];
  vocab: string[];
  image: { id: string; brief: string };
}

export interface TargetWord {
  word: string;
  pos: string;
  definition: string;
  pages: number[];
}

// An above-level word the book needs, with its own definition (shown in purple, not yellow).
export type GlossedWord = TargetWord;

// A tappable word and which list it comes from.
export interface TapWord {
  entry: TargetWord;
  kind: "target" | "glossed";
}

export interface Book {
  id: string;
  schema_version: 2;
  title: string;
  series: string;
  level: string;
  status: "draft" | "level-checked" | "reviewed" | "published";
  target_words: TargetWord[];
  glossed_words: GlossedWord[];
  pages: Page[];
}
