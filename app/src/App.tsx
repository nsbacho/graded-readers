import { useCallback, useEffect, useState } from "react";
import books from "virtual:books";
import type { Book, TapWord } from "./book";
import { ReadAlongText } from "./readAloud/ReadAlongText";
import { useReadAloud } from "./readAloud/useReadAloud";
import { WordCard } from "./TapWords";

// Routes live in the URL hash so the static site needs no server setup:
//   #/                 book list
//   #/<book id>/<page> one page of a book
function useHash(): string {
  const [hash, setHash] = useState(window.location.hash);
  useEffect(() => {
    const onChange = () => setHash(window.location.hash);
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return hash;
}

export function App() {
  const [, id, pageParam] = useHash().split("/");
  if (id === "credits") return <Credits />;
  const book = books.find((b) => b.id === id);
  if (!book) return <BookList />;
  const index = Math.min(Math.max(Number(pageParam) || 1, 1), book.pages.length) - 1;
  return <Reader book={book} index={index} />;
}

function BookList() {
  return (
    <main className="list">
      <h1>Books</h1>
      <ul>
        {books.map((b) => (
          <li key={b.id}>
            <a href={`#/${b.id}/1`}>
              <span className="title">{b.title}</span>
              <span className="meta">
                {b.id} · {b.level} · {b.series} · {b.status}
              </span>
            </a>
          </li>
        ))}
      </ul>
      <footer>
        <a href="#/credits">Credits</a>
      </footer>
    </main>
  );
}

function Credits() {
  return (
    <main className="credits">
      <header>
        <a href="#/">← Books</a>
        <h1>Credits</h1>
      </header>

      <p>The stories and word meanings in this app are original. They were written for this project.</p>

      <h2>Word and grammar levels</h2>
      <p>
        Vocabulary levels based on the CEFR-J Wordlist Version 1.5, compiled by Yukio Tono, Tokyo
        University of Foreign Studies. <a href="http://www.cefr-j.org/">http://www.cefr-j.org/</a>
      </p>
      <p>
        Grammar levels based on the CEFR-J Grammar Profile, compiled by Yukio Tono, Tokyo
        University of Foreign Studies. <a href="http://www.cefr-j.org/">http://www.cefr-j.org/</a>
      </p>

      <p className="version">Version {__APP_VERSION__}</p>
    </main>
  );
}

function Reader({ book, index }: { book: Book; index: number }) {
  const page = book.pages[index];
  const last = book.pages.length - 1;
  const readAloud = useReadAloud(page.sentences, `${book.id}/${index}`);
  const [word, setWord] = useState<TapWord | null>(null);
  const closeWord = useCallback(() => setWord(null), []);
  const go = (i: number) => {
    window.location.hash = `#/${book.id}/${i + 1}`;
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (word) return; // the word card is open
      if (e.key === "ArrowRight" && index < last) go(index + 1);
      if (e.key === "ArrowLeft" && index > 0) go(index - 1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <main className="reader">
      <header>
        <a href="#/">← Books</a>
        <h1>{book.title}</h1>
      </header>

      <figure className="picture" aria-label="Picture placeholder">
        <span className="picture-id">{page.image.id}</span>
        <p>{page.image.brief}</p>
      </figure>

      {readAloud.available && (
        <button
          className={`play${readAloud.playing ? " playing" : ""}`}
          onClick={readAloud.playing ? readAloud.stop : readAloud.play}
          aria-label={readAloud.playing ? "Stop reading" : "Read this page aloud"}
        >
          <span aria-hidden="true">{readAloud.playing ? "■" : "▶"}</span>
          {readAloud.playing ? "Stop" : "Play"}
        </button>
      )}

      <ReadAlongText
        sentences={page.sentences}
        position={readAloud.position}
        targets={book.target_words}
        glossed={book.glossed_words}
        onTap={setWord}
      />

      <nav>
        <button onClick={() => go(index - 1)} disabled={index === 0}>
          Back
        </button>
        <span>
          Page {page.page} of {book.pages.length}
        </span>
        <button onClick={() => go(index + 1)} disabled={index === last}>
          Next
        </button>
      </nav>

      {word && <WordCard word={word} onClose={closeWord} />}
    </main>
  );
}
