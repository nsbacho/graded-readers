import { useEffect, useRef } from "react";
import type { TargetWord } from "./book";

// Tap-a-word. Target words are highlighted buttons (drawn by readAloud/ReadAlongText.tsx);
// tapping one opens a card with its simple definition from the book file. Other words are plain text: the book files only
// define target words, and the app must not add definitions of its own.

// Finds the target word a piece of text stands for: same word, any case, or its plural (-s, -es).
export function findTarget(piece: string, targets: TargetWord[]): TargetWord | undefined {
  const w = piece.toLowerCase();
  return targets.find((t) => {
    const base = t.word.toLowerCase();
    return w === base || w === base + "s" || w === base + "es";
  });
}

// The definition card. Closes with its button, the Escape key, or a tap outside it.
export function WordCard({ word, onClose }: { word: TargetWord; onClose: () => void }) {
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
        className="word-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="word-card-word"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 id="word-card-word">{word.word}</h2>
        <p>{word.definition}</p>
        <button ref={closeRef} type="button" onClick={onClose}>
          OK
        </button>
      </div>
    </div>
  );
}
