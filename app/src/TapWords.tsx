import { useEffect, useRef } from "react";
import type { TargetWord } from "./book";

// Tap-a-word. Target words are highlighted buttons; tapping one opens a card with its
// simple definition from the book file. Other words are plain text: the book files only
// define target words, and the app must not add definitions of its own.

// Finds the target word a piece of text stands for: same word, any case, or its plural (-s, -es).
export function findTarget(piece: string, targets: TargetWord[]): TargetWord | undefined {
  const w = piece.toLowerCase();
  return targets.find((t) => {
    const base = t.word.toLowerCase();
    return w === base || w === base + "s" || w === base + "es";
  });
}

// One sentence, with each target word as a button.
export function Sentence({
  text,
  targets,
  onTap,
}: {
  text: string;
  targets: TargetWord[];
  onTap: (t: TargetWord) => void;
}) {
  // Split into words and the bits between them, keeping both, so the text reads exactly as written.
  const parts = text.split(/([A-Za-z']+)/);
  return (
    <p>
      {parts.map((part, i) => {
        const t = i % 2 === 1 ? findTarget(part, targets) : undefined;
        if (!t) return part;
        return (
          <button key={i} type="button" className="target-word" onClick={() => onTap(t)}>
            {part}
          </button>
        );
      })}
    </p>
  );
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
