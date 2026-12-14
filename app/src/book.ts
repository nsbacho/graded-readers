// Types for a book file, matching content/schema/book.schema.yaml (schema_version 1).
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

export interface Book {
  id: string;
  schema_version: 1;
  title: string;
  series: string;
  level: string;
  status: "draft" | "level-checked" | "reviewed" | "published";
  target_words: TargetWord[];
  pages: Page[];
}
