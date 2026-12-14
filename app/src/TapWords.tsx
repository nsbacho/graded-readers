import { useEffect, useRef } from "react";
import type { TapWord, TargetWord } from "./book";

// Tap-a-word. Target words (yellow) and glossed above-level words (purple) are highlighted buttons
// (drawn by readAloud/ReadAlongText.tsx); tapping one opens a card with its simple definition from the book file.
// Other words are plain text: the book files only define these words, and the app must not add definitions of its own.

// Finds the target word a piece of text stands for: same word, any case, or its plural (-s, -es).
export function findTarget(piece: string, targets: TargetWord[]): TargetWord | undefined {
  const w = piece.toLowerCase();
  return targets.find((t) => {
    const base = t.word.toLowerCase();
    return w === base || w === base + "s" || w === base + "es";
  });
}

// Finds the tappable word a piece of text stands for: target words first, then glossed words.
export function findTapWord(piece: string, targets: TargetWord[], glossed: TargetWord[]): TapWord | undefined {
  const target = findTarget(piece, targets);
  if (target) return { entry: target, kind: "target" };
  const g = findTarget(piece, glossed);
  return g ? { entry: g, kind: "glossed" } : undefined;
}

// The definition card. Closes with its button, the Escape key, or a tap outside it.
export function WordCard({ word, onClose }: { word: TapWord; onClose: () => void }) {
  const closeRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="word-backdrop" onClick={onClose}>
      <div
        className={`word-card ${word.kind}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby="word-card-word"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 id="word-card-word">{word.entry.word}</h2>
        {word.kind === "glossed" && <p className="word-kind">A harder word</p>}
        <p>{word.entry.definition}</p>
        <button ref={closeRef} type="button" onClick={onClose}>
          OK
        </button>
      </div>
    </div>
  );
}
