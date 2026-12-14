# App

The web app for reading the books: Vite + React + TypeScript, built as a static site.

The app reads book files from `/content/books` and never contains story text of its own.
At build time, `books-plugin.ts` loads every `content/books/<level>/<id>.yaml`, checks it against
`content/schema/book.schema.yaml` (plus file name = id and folder = level), and bundles the books
as the `virtual:books` module. A book that fails the check stops the build.

## Run it

```sh
cd app
npm install
npm run dev      # http://localhost:5173, reloads when a book file changes
npm run build    # static site in app/dist
```

## Screens

- `#/`: list of books
- `#/credits`: Credits page (CEFR-J citations, a note that stories and definitions are original, and the app version). Linked from the bottom of the book list.
- `#/<book id>/<page>`: one page of a book. The picture is a placeholder box showing the page's image brief.
  Back/Next buttons and the arrow keys turn pages.
  Tap-a-word: the book's target words are highlighted on every page (also in plural form, e.g. "hats").
  Tapping one opens a card with the word and its `definition` from `target_words`. Other words are
  plain text, because the book files only define target words.
  Glossed words (`glossed_words`: a few above-level words a book needs, like "sand") are tappable
  too, in light purple instead of yellow; their card says "A harder word".
  The Play button reads the page aloud (see below).

## Read-along

`src/readAloud/` reads the current page aloud with the browser's text-to-speech (Web Speech API),
one sentence at a time, highlighting the sentence and, where the voice reports word boundaries,
the word being spoken. Some voices (e.g. Chrome's online Google voices) don't report words; those
fall back to sentence highlighting. It picks an American English voice at rate 0.8 for young readers.
Reading stops when the page turns. If the browser has no speech support, the Play button is hidden.
Target words stay tappable while the page is read.

The audio source sits behind the `ReadAloudSource` interface (`types.ts`), so recorded audio can
replace text-to-speech later by adding a new source and changing one line in `useReadAloud.ts`.

Not built yet: recorded audio, exercises, progress.

## Versioning

The app version lives in `app/package.json` and is shown on the Credits page (read at build time).
Book files have their own `schema_version`, which changes only with the schema.

- Stay on 0.x until Nick calls the app launch-ready (then 1.0.0).
- Bump the minor version for each new app feature (0.3.0 → 0.4.0), the patch for fixes (0.3.0 → 0.3.1).
- Make the bump in the feature's own PR. After it merges, tag the merge commit `vX.Y.Z` and
  create a GitHub release with a one-line summary.

History: 0.1.0 reading screen, 0.2.0 tap-a-word, 0.3.0 read-along (and the Credits page), 0.4.0 glossed words (schema v2).
